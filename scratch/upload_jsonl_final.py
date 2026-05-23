import boto3
from botocore.client import Config
import os
import sys
import json

def upload_jsonl_only():
    endpoint = "http://localhost:9000"
    access_key = "admin"
    secret_key = "admin123"
    bucket_name = "auramarket-raw"
    
    source_json = r"d:\EMSI\S8\PFA\PFA\data\processed\unified_dataset.json"
    target_jsonl = r"d:\EMSI\S8\PFA\PFA\data\processed\unified_dataset.jsonl"

    print("=" * 60)
    print("      AuraMarket JSON to JSONL MinIO Key Alignment")
    print("=" * 60)
    
    if not os.path.exists(source_json):
        print(f"[-] Error: Source JSON file not found at {source_json}")
        sys.exit(1)

    try:
        # Step 1: Ensure JSONL file exists locally
        if not os.path.exists(target_jsonl):
            print(f"[*] Converting standard JSON to JSONL...")
            with open(source_json, "r", encoding="utf-8") as f:
                data = json.load(f)
            with open(target_jsonl, "w", encoding="utf-8") as f:
                for item in data:
                    f.write(json.dumps(item, ensure_ascii=False) + "\n")
            print(f"[+] Saved local JSONL to {target_jsonl}")
        else:
            print(f"[+] Local JSONL already exists at {target_jsonl}")

        # Step 2: Connect to MinIO
        s3 = boto3.client(
            's3',
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            config=Config(signature_version='s3v4')
        )
        
        # Step 3: Delete the old unified_dataset.json key from MinIO
        old_key = "unified_dataset.json"
        try:
            s3.head_object(Bucket=bucket_name, Key=old_key)
            print(f"[!] Deleting obsolete object '{old_key}' from MinIO...")
            s3.delete_object(Bucket=bucket_name, Key=old_key)
            print(f"[+] '{old_key}' deleted successfully.")
        except Exception:
            print(f"[*] No old '{old_key}' object to clean up.")

        # Step 4: Upload the new unified_dataset.jsonl key to MinIO
        new_key = "unified_dataset.jsonl"
        print(f"[*] Uploading '{os.path.basename(target_jsonl)}' to bucket '{bucket_name}' as '{new_key}'...")
        s3.upload_file(target_jsonl, bucket_name, new_key)
        print(f"[+] Upload completed successfully! Registered as '{new_key}' in MinIO.")

    except Exception as e:
        print(f"[-] Error during upload execution: {e}")
        sys.exit(1)

    print("=" * 60)

if __name__ == "__main__":
    upload_jsonl_only()
