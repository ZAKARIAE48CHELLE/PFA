import boto3
from botocore.client import Config
import os
import sys

def upload_file():
    endpoint = "http://localhost:9000"
    access_key = "admin"
    secret_key = "admin123"
    bucket_name = "auramarket-raw"
    
    file_path = r"d:\EMSI\S8\PFA\PFA\data\processed\unified_dataset.json"
    object_name = "unified_dataset.json"

    print("=" * 60)
    print("            AuraMarket MinIO Dataset Uploader")
    print("=" * 60)
    
    if not os.path.exists(file_path):
        print(f"[-] Error: File not found at {file_path}")
        sys.exit(1)

    try:
        # Initialize boto3 S3 client for MinIO
        s3 = boto3.client(
            's3',
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            config=Config(signature_version='s3v4')
        )
        
        # Verify or create the bucket
        try:
            s3.head_bucket(Bucket=bucket_name)
            print(f"[+] MinIO Bucket '{bucket_name}' already exists.")
        except Exception:
            print(f"[!] MinIO Bucket '{bucket_name}' not found. Creating bucket...")
            s3.create_bucket(Bucket=bucket_name)
            print(f"[+] MinIO Bucket '{bucket_name}' created successfully.")

        # Upload the dataset
        print(f"[*] Uploading '{os.path.basename(file_path)}' to bucket '{bucket_name}'...")
        s3.upload_file(file_path, bucket_name, object_name)
        print(f"[+] Upload completed successfully! File registered as '{object_name}' in MinIO.")

    except Exception as e:
        print(f"[-] Failed to upload file to MinIO: {e}")
        print("Please make sure MinIO container is running and healthy on port 9000!")
        sys.exit(1)

    print("=" * 60)

if __name__ == "__main__":
    upload_file()
