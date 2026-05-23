import os
import sys

# Add project root and scraper path to sys.path to prevent import errors
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.dirname(CURRENT_DIR)
ROOT_DIR = os.path.dirname(SRC_DIR)

sys.path.insert(0, ROOT_DIR)
sys.path.insert(0, os.path.join(SRC_DIR, "scrapers"))

import json
import time
import uuid
import queue
import logging
import hashlib
import threading
import subprocess
from datetime import datetime
from flask import Flask, request, jsonify, Response
from flask_cors import CORS
import boto3
from botocore.client import Config

# Import dynamic scraper
from dynamic_scraper import scrape_dynamic_url, price_to_float, TODAY

app = Flask(__name__)
CORS(app)

# --- DIRECTORIES ---
PFA_ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_RAW = os.path.join(PFA_ROOT, "data", "raw")
DATA_PROCESSED = os.path.join(PFA_ROOT, "data", "processed")

os.makedirs(DATA_RAW, exist_ok=True)
os.makedirs(DATA_PROCESSED, exist_ok=True)

# --- GLOBAL PIPELINE STATE ---
pipeline_state = {
    "status": "IDLE",       # IDLE, SCRAPING, RAW_ARCHIVING, CLEANING, PROCESSED_ARCHIVING, MINIO_UPLOAD, DATABASE_INGESTION, COMPLETE, FAILED
    "progress": 0,          # percentage 0 to 100
    "current_url": None,
    "source": None,
    "limit": 50,
    "mode": "overwrite",
    "scraped_count": 0,
    "start_time": None,
    "end_time": None,
    "error_message": None
}

log_queue = queue.Queue()

# --- CUSTOM LOGGING HANDLER TO CAPTURE LOGS FOR SSE ---
class SSELogHandler(logging.Handler):
    def emit(self, record):
        log_entry = self.format(record)
        log_queue.put(log_entry)

# Setup Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
root_logger = logging.getLogger()
sse_handler = SSELogHandler()
sse_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", "%H:%M:%S"))
root_logger.addHandler(sse_handler)

log = logging.getLogger("etl_orchestrator")

# --- MINIO CONFIG ---
MINIO_ENDPOINT = "http://localhost:9000"
MINIO_ACCESS_KEY = "admin"
MINIO_SECRET_KEY = "admin123"
BUCKET_NAME = "auramarket-raw"
EUR_TO_MAD = 10.85

def get_minio_client():
    return boto3.client(
        's3',
        endpoint_url=MINIO_ENDPOINT,
        aws_access_key_id=MINIO_ACCESS_KEY,
        aws_secret_access_key=MINIO_SECRET_KEY,
        config=Config(signature_version='s3v4')
    )

# --- CLEANING & NORMALIZATION ENGINE ---

def make_row_id(source: str, link: str) -> str:
    h = hashlib.md5(f"{source}|{link}".encode()).hexdigest()[:12]
    return f"{source[:3].upper()}_{h}"

def clean_title(title: str) -> str:
    if not title:
        return ""
    return re.sub(r"\s+", " ", title).strip()

import re

def normalize_and_clean_record(item: dict) -> dict:
    """Normalize a raw scraped item to match the warehouse final schema."""
    source = item.get("source", "Unknown")
    link = item.get("link", "").strip()
    row_id = make_row_id(source, link)
    
    p_init = item.get("prixInitial")
    p_offre = item.get("prixOffre")
    currency = item.get("monnaie", "MAD")
    
    # Case B: Only offer exists
    if p_init is None and p_offre is not None:
        p_init = p_offre
        p_offre = None
    # Case C: Identical prices
    elif p_init is not None and p_offre is not None and p_init == p_offre:
        p_offre = None
        
    # Currency conversion
    p_init_mad = p_init
    p_offre_mad = p_offre
    if currency == "EUR" and p_init is not None:
        p_init_mad = round(p_init * EUR_TO_MAD, 2)
        if p_offre is not None:
            p_offre_mad = round(p_offre * EUR_TO_MAD, 2)
            
    # Discount pct
    discount_pct = None
    if p_init_mad and p_offre_mad and p_init_mad > p_offre_mad:
        discount_pct = round((p_init_mad - p_offre_mad) / p_init_mad * 100, 2)
        
    return {
        "id": row_id,
        "source": source,
        "title_clean": clean_title(item.get("titre", "")),
        "price_initial": p_init,
        "price_offre": p_offre,
        "currency": currency,
        "price_initial_mad": p_init_mad,
        "price_offre_mad": p_offre_mad,
        "eur_to_mad_rate": EUR_TO_MAD if currency == "EUR" else None,
        "discount_pct": discount_pct,
        "seller": item.get("seller", "Unknown"),
        "location": item.get("location", "Maroc"),
        "category": item.get("categorie", "Informatique"),
        "rating": price_to_float(item.get("rating")) if item.get("rating") else None,
        "date": item.get("date", TODAY),
        "link": link,
        "offre_type": "pourcentage" if discount_pct else "",
        "is_duplicate": False
    }

# --- PIPELINE THREAD RUNNER ---

def run_pipeline_thread(url: str, limit: int, mode: str):
    global pipeline_state
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log.info("=" * 60)
    log.info(f"🚀 STARTING DYNAMIC ETL PIPELINE | RUN ID: {timestamp}")
    log.info(f"Target URL: {url} | Limit: {limit} | Mode: {mode}")
    log.info("=" * 60)
    
    try:
        # --- STAGE 1: SCRAPING ---
        pipeline_state["status"] = "SCRAPING"
        pipeline_state["progress"] = 10
        log.info("[STAGE 1/6] Running Dynamic Scraper...")
        
        source, raw_items = scrape_dynamic_url(url, limit)
        pipeline_state["source"] = source
        pipeline_state["scraped_count"] = len(raw_items)
        log.info(f"[+] Successfully scraped {len(raw_items)} items from source: {source}")
        
        if not raw_items:
            raise Exception("No items scraped from the target URL. Aborting pipeline.")
            
        # --- STAGE 2: RAW ARCHIVING ---
        pipeline_state["status"] = "RAW_ARCHIVING"
        pipeline_state["progress"] = 25
        log.info("[STAGE 2/6] Archiving raw scraper JSON payload...")
        
        raw_filename = f"{source.lower()}_{timestamp}.json"
        raw_local_path = os.path.join(DATA_RAW, raw_filename)
        with open(raw_local_path, "w", encoding="utf-8") as f:
            json.dump(raw_items, f, ensure_ascii=False, indent=2)
            
        log.info(f"[*] Saved raw data locally to {raw_local_path}")
        
        # Upload raw to MinIO structured layout (Bronze Landing Zone & Archive)
        s3 = get_minio_client()
        
        # 1. Bronze Layer (Landing Zone)
        bronze_key = f"bronze/raw/{source.lower()}/{raw_filename}"
        log.info(f"[*] Registering in Bronze Layer: '{bronze_key}'...")
        s3.upload_file(raw_local_path, BUCKET_NAME, bronze_key)
        
        # 2. Archive Cold backup
        archive_raw_key = f"archive/raw/{source.lower()}/{raw_filename}"
        log.info(f"[*] Uploading Raw Cold Backup to: '{archive_raw_key}'...")
        s3.upload_file(raw_local_path, BUCKET_NAME, archive_raw_key)
        
        log.info("[+] Raw dataset successfully structured in MinIO Bronze & Archive.")
        
        # --- STAGE 3: CLEANING & MERGING ---
        pipeline_state["status"] = "CLEANING"
        pipeline_state["progress"] = 40
        log.info("[STAGE 3/6] Cleaning and normalizing records...")
        
        cleaned_items = [normalize_and_clean_record(item) for item in raw_items]
        
        # Ingestion mode logic: Overwrite or Append
        target_json_path = os.path.join(DATA_PROCESSED, "unified_dataset.json")
        target_jsonl_path = os.path.join(DATA_PROCESSED, "unified_dataset.jsonl")
        
        merged_records = []
        if mode == "append" and os.path.exists(target_json_path):
            log.info("[*] Append Mode: Loading existing processed dataset...")
            try:
                with open(target_json_path, "r", encoding="utf-8") as f:
                    merged_records = json.load(f)
                log.info(f"[+] Loaded {len(merged_records)} existing processed records.")
            except Exception as e:
                log.warning(f"[-] Could not read existing dataset: {e}. Starting fresh.")
                
        # Merge batch
        existing_ids = {r["id"] for r in merged_records}
        new_added = 0
        for r in cleaned_items:
            if r["id"] not in existing_ids:
                merged_records.append(r)
                existing_ids.add(r["id"])
                new_added += 1
                
        log.info(f"[+] Cleaned batch: {len(cleaned_items)} records ({new_added} unique new records merged).")
        
        # Save local JSON
        with open(target_json_path, "w", encoding="utf-8") as f:
            json.dump(merged_records, f, ensure_ascii=False, indent=2)
        log.info(f"[*] Saved unified processed JSON dataset to {target_json_path}")
        
        # Save local JSONL (JSON Lines delimited)
        with open(target_jsonl_path, "w", encoding="utf-8") as f:
            for item in merged_records:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
        log.info(f"[*] Successfully converted unified dataset to JSONL at {target_jsonl_path}")
        
        # --- STAGE 4: PROCESSED ARCHIVING ---
        pipeline_state["status"] = "PROCESSED_ARCHIVING"
        pipeline_state["progress"] = 55
        log.info("[STAGE 4/6] Creating processed clean backup file...")
        
        processed_filename = f"unified_{source.lower()}_{timestamp}.jsonl"
        processed_local_path = os.path.join(DATA_PROCESSED, processed_filename)
        
        # Save timestamped JSONL copy
        with open(processed_local_path, "w", encoding="utf-8") as f:
            for item in merged_records:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
                
        # Upload processed to MinIO structured layout (Silver Clean Zone & Archive)
        
        # 1. Silver Layer (Clean Zone)
        silver_key = f"silver/processed/{source.lower()}/{processed_filename}"
        log.info(f"[*] Registering in Silver Layer: '{silver_key}'...")
        s3.upload_file(processed_local_path, BUCKET_NAME, silver_key)
        
        # 2. Archive Cold backup
        archive_processed_key = f"archive/processed/{source.lower()}/{processed_filename}"
        log.info(f"[*] Uploading Processed Cold Backup to: '{archive_processed_key}'...")
        s3.upload_file(processed_local_path, BUCKET_NAME, archive_processed_key)
        
        log.info("[+] Processed dataset successfully structured in MinIO Silver & Archive.")
        
        # --- STAGE 5: MAIN PIPELINE INGESTION ---
        pipeline_state["status"] = "MINIO_UPLOAD"
        pipeline_state["progress"] = 70
        log.info("[STAGE 5/6] Registering active unified dataset for warehouse pipeline...")
        
        # Deleting old active keys to prevent cursor state blocks
        active_keys = ["unified_dataset.json", "gold/active/unified_dataset.json"]
        for key in active_keys:
            try:
                s3.head_object(Bucket=BUCKET_NAME, Key=key)
                log.info(f"[*] Deleting old active key '{key}' from MinIO...")
                s3.delete_object(Bucket=BUCKET_NAME, Key=key)
            except Exception:
                pass
            
        # 1. Gold Layer (Active Store)
        gold_key = "gold/active/unified_dataset.json"
        log.info(f"[*] Uploading to Gold Layer: '{gold_key}'...")
        s3.upload_file(target_jsonl_path, BUCKET_NAME, gold_key)
        
        # 2. Backward Compatibility Key (Root path required by Airbyte Source config)
        log.info("[*] Uploading root compatibility key 'unified_dataset.json'...")
        s3.upload_file(target_jsonl_path, BUCKET_NAME, "unified_dataset.json")
        
        log.info("[+] Active dataset loaded in MinIO Gold Layer and Root. Ingestion channel is ready.")
        
        # --- STAGE 6: DATABASE INGESTION ---
        pipeline_state["status"] = "DATABASE_INGESTION"
        pipeline_state["progress"] = 85
        log.info("[STAGE 6/6] Triggering Airflow ETL pipeline via Docker CLI wrapper...")
        
        # Run CLI command to trigger the Airflow DAG
        cmd_trigger = ["docker", "exec", "airflow", "airflow", "dags", "trigger", "auramarket_pipeline"]
        res_trigger = subprocess.run(cmd_trigger, capture_output=True, text=True)
        log.info(f"Airflow command response: {res_trigger.stdout.strip()}")
        
        if res_trigger.returncode != 0:
            raise Exception(f"Failed to trigger Airflow DAG: {res_trigger.stderr}")
            
        log.info("[*] DAG triggered successfully. Polling progress state...")
        
        # Polling loop
        success = False
        attempts = 0
        max_attempts = 60 # 60 * 5s = 5 minutes timeout
        
        while attempts < max_attempts:
            time.sleep(5)
            attempts += 1
            
            cmd_poll = ["docker", "exec", "airflow", "airflow", "dags", "list-runs", "-d", "auramarket_pipeline", "-o", "json"]
            res_poll = subprocess.run(cmd_poll, capture_output=True, text=True)
            
            if res_poll.returncode == 0:
                try:
                    runs = json.loads(res_poll.stdout)
                    if runs:
                        latest_run = runs[0]
                        state = latest_run.get("state", "unknown")
                        log.info(f"[*] Polling Airflow: latest run is '{state}' (attempt {attempts}/{max_attempts})")
                        
                        if state == "success":
                            success = True
                            break
                        elif state == "failed":
                            raise Exception("Airflow pipeline DAG run failed. Check Airflow dashboard on port 8086.")
                except Exception as pe:
                    log.warning(f"[-] Parsing Airflow runs error: {pe}")
            else:
                log.warning(f"[-] Polling command error: {res_poll.stderr}")
                
        if not success:
            raise Exception("Airflow pipeline timed out during catalog database ingestion.")
            
        # Pipeline complete!
        pipeline_state["status"] = "COMPLETE"
        pipeline_state["progress"] = 100
        pipeline_state["end_time"] = datetime.now().isoformat()
        log.info("=" * 60)
        log.info("🎉 DYNAMIC ETL PIPELINE COMPLETED SUCCESSFULLY!")
        log.info(f"Processed results loaded directly into PostgreSQL catalog 'produits' & 'offres'.")
        log.info("=" * 60)
        
    except Exception as e:
        log.error(f"❌ PIPELINE ERROR: {e}")
        pipeline_state["status"] = "FAILED"
        pipeline_state["error_message"] = str(e)
        pipeline_state["end_time"] = datetime.now().isoformat()
        log.info("=" * 60)
        log.info("❌ PIPELINE RUN TERMINATED PREMATURELY.")
        log.info("=" * 60)

# --- ENDPOINTS ---

@app.route("/api/etl/trigger", methods=["POST"])
def trigger_pipeline():
    global pipeline_state
    
    if pipeline_state["status"] in ["SCRAPING", "RAW_ARCHIVING", "CLEANING", "PROCESSED_ARCHIVING", "MINIO_UPLOAD", "DATABASE_INGESTION"]:
        return jsonify({"error": "Pipeline already active. Please wait until complete."}), 400
        
    data = request.get_json(silent=True) or {}
    url = data.get("url", "").strip()
    limit = int(data.get("limit", 20))
    mode = data.get("mode", "overwrite").strip().lower()
    
    if not url:
        return jsonify({"error": "Target URL is required."}), 400
        
    if mode not in ["overwrite", "append"]:
        mode = "overwrite"
        
    # Reset State
    pipeline_state = {
        "status": "SCRAPING",
        "progress": 0,
        "current_url": url,
        "source": None,
        "limit": limit,
        "mode": mode,
        "scraped_count": 0,
        "start_time": datetime.now().isoformat(),
        "end_time": None,
        "error_message": None
    }
    
    # Spawn background execution thread
    threading.Thread(target=run_pipeline_thread, args=(url, limit, mode), daemon=True).start()
    
    return jsonify({
        "success": True,
        "message": "Dynamic ETL pipeline triggered successfully.",
        "state": pipeline_state
    })

@app.route("/api/etl/status", methods=["GET"])
def get_status():
    global pipeline_state
    return jsonify(pipeline_state)

@app.route("/api/etl/logs/stream", methods=["GET"])
def logs_stream():
    """Server-Sent Events (SSE) log stream for real-time log terminal output."""
    def generate():
        # Yield first few queued log lines if they exist
        while not log_queue.empty():
            yield f"data: {log_queue.get()}\n\n"
            
        while True:
            try:
                # Wait for next log entry
                log_line = log_queue.get(timeout=1.0)
                yield f"data: {log_line}\n\n"
            except queue.Empty:
                # Send simple keepalive comment to prevent browser timeout
                yield ": keepalive\n\n"
                
    return Response(generate(), mimetype="text/event-stream")

if __name__ == "__main__":
    log.info("🚀 Starting isolated ETL Control Orchestrator API on port 5005")
    app.run(host="0.0.0.0", port=5005, debug=False)
