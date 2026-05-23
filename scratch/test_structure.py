import boto3
from botocore.client import Config

# Connect to MinIO and list keys inside the bucket
s3 = boto3.client(
    's3',
    endpoint_url="http://localhost:9000",
    aws_access_key_id="admin",
    aws_secret_access_key="admin123",
    config=Config(signature_version='s3v4')
)

print("--- Listing MinIO Bucket Files & Structure ---")
try:
    resp = s3.list_objects_v2(Bucket="auramarket-raw")
    if 'Contents' in resp:
        for obj in resp['Contents']:
            print(f"Key: {obj['Key']:<65} | Size: {obj['Size']} bytes")
    else:
        print("Bucket is empty!")
except Exception as e:
    print("Error listing MinIO files:", e)
