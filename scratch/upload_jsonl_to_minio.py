import boto3
from botocore.client import Config
import os
import sys
import json

def convert_and_upload():
    endpoint = "http://localhost:9000"
    access_key = "admin"
    secret_key = "admin123"
    bucket_name = "auramarket-raw"
    
    source_json = r"d:\EMSI\S8\PFA\PFA\data\processed\unified_dataset.json"
    target_jsonl = r"d:\EMSI\S8\PFA\PFA\data\processed\unified_dataset.jsonl"
    object_name = "unified_dataset.json"

    print("=" * 60)
    print("      AuraMarket JSON to JSONL MinIO Uploader")
    print("=" * 60)
    
    if not os.path.exists(source_json):
        print(f"[-] Error: Source JSON file not found at {source_json}")
        sys.exit(1)

    try:
        # Step 1: Load standard JSON and convert to JSONL
        print(f"[*] Reading standard JSON from {source_json}...")
        with open(source_json, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        if not isinstance(data, list):
            print("[-] Error: Expected standard JSON to contain a list of objects.")
            sys.exit(1)
            
        print(f"[+] Loaded {len(data)} items. Converting to JSONL (JSON Lines) format...")
        with open(target_jsonl, "w", encoding="utf-8") as f:
            for item in data:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
        print(f"[+] Successfully converted and saved local JSONL file to {target_jsonl}")

        # Step 2: Initialize boto3 client
        s3 = boto3.client(
            's3',
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            config=Config(signature_version='s3v4')
        )
        
        # Step 3: Delete existing file from MinIO
        try:
            print(f"[*] Checking for existing '{object_name}' in bucket '{bucket_name}'...")
            s3.head_object(Bucket=bucket_name, Key=object_name)
            print(f"[!] Found existing object. Deleting '{object_name}' from MinIO...")
            s3.delete_object(Bucket=bucket_name, Key=object_name)
            print(f"[+] Deleted successfully.")
        except Exception:
            print(f"[*] No existing '{object_name}' object found in bucket (or bucket empty).")

        # Step 4: Verify/Create the bucket
        try:
            s3.head_bucket(Bucket=bucket_name)
            print(f"[+] MinIO Bucket '{bucket_name}' is ready.")
        except Exception:
            print(f"[!] MinIO Bucket '{bucket_name}' not found. Creating bucket...")
            s3.create_bucket(Bucket=bucket_name)
            print(f"[+] MinIO Bucket '{bucket_name}' created successfully.")

        # Step 5: Upload the new JSONL file under the name unified_dataset.json
        print(f"[*] Uploading '{os.path.basename(target_jsonl)}' to bucket '{bucket_name}' as '{object_name}'...")
        s3.upload_file(target_jsonl, bucket_name, object_name)
        print(f"[+] Upload completed successfully! File registered as '{object_name}' (JSONL format) in MinIO.")

    except Exception as e:
        print(f"[-] Failed during convert and upload: {e}")
        sys.exit(1)

    print("=" * 60)

if __name__ == "__main__":
    convert_and_upload()
