import requests
import time

url = "http://localhost:5005/api/etl/trigger"
payload = {
    "url": "https://www.amazon.fr/-/en/gp/new-releases/?ref_=nav_cs_newreleases",
    "limit": 10,
    "mode": "overwrite"
}

print("Triggering ETL pipeline...")
resp = requests.post(url, json=payload)
print("Response:", resp.json())

# Poll status
status_url = "http://localhost:5005/api/etl/status"
for i in range(120): # poll for up to 10 minutes (600s)
    time.sleep(5)
    status_resp = requests.get(status_url).json()
    status = status_resp.get("status")
    progress = status_resp.get("progress")
    print(f"[{i*5}s] Status: {status} | Progress: {progress}%")
    
    if status == "COMPLETE":
        print("ETL Pipeline completed successfully!")
        break
    elif status == "FAILED":
        print("ETL Pipeline failed! Error:", status_resp.get("error_message"))
        break
