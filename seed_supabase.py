import os
import sys
import random
import json
import urllib.request
from urllib.error import HTTPError
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Add the project root to sys.path so we can import app modules
sys.path.insert(0, str(Path(__file__).parent))

from app.config.settings import settings

def send_dummy_data_to_supabase():
    print("Preparing to send dummy audit logs directly to Supabase...")
    
    if not settings.has_supabase_config:
        print("❌ Error: Supabase is not configured in .env")
        return

    # Predefined dummy devices
    devices = [
        {"serial": "WD-WCC6Y1R3", "type": "HDD"},
        {"serial": "SAMSUNG-S3Z2NB0K545", "type": "SSD"},
        {"serial": "ST1000DM010-2EP102", "type": "HDD"},
        {"serial": "KINGSTON-SA400S37240G", "type": "SSD"},
        {"serial": "CRUCIAL-CT500MX500SSD1", "type": "SSD"}
    ]
    
    users = ["admin_user", "operator_1", "operator_2"]
    
    results = [
        ("SUCCESS", ""),
        ("SUCCESS", ""),
        ("SUCCESS", ""),
        ("SUCCESS", ""),
        ("FAILED", "Sector 4096 read timeout"),
        ("FAILED", "Device disconnected abruptly"),
        ("CANCELLED", "Operator aborted process")
    ]
    
    now = datetime.now(timezone.utc)
    from uuid import uuid4
    
    # We will build a list of dictionaries that match the column structure of the remote database.
    # Remote table name is assumed to be `audit_logs`
    payload = []
    
    for i in range(15):
        device = random.choice(devices)
        user = random.choice(users)
        result, error = random.choice(results)
        
        days_ago = random.randint(0, 30)
        hours_ago = random.randint(0, 23)
        past_time = now - timedelta(days=days_ago, hours=hours_ago)
        duration_sec = random.randint(300, 7200)
        
        entry = {
            "id": str(uuid4()),
            "user_id": user,
            "operation_type": "SECURE_WIPE",
            "device_serial": device["serial"],
            "started_at": past_time.isoformat(),
            "completed_at": (past_time + timedelta(seconds=duration_sec)).isoformat(),
            "duration_seconds": duration_sec,
            "result": result,
            "error_details": error,
            "synced_to_cloud": True # True because we are sending it directly to the cloud
        }
        payload.append(entry)
        
    url = f"{settings.supabase_url}/rest/v1/audit_logs"
    headers = {
        "apikey": settings.supabase_key,
        "Authorization": f"Bearer {settings.supabase_key}",
        "Content-Type": "application/json",
        "Prefer": "return=minimal"
    }
    
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    
    try:
        with urllib.request.urlopen(req) as response:
            if response.status in (200, 201, 204):
                print("✅ Successfully injected 15 dummy audit logs directly into Supabase 'audit_logs' table.")
            else:
                print(f"⚠️ Unexpected status from Supabase: {response.status}")
    except HTTPError as e:
        error_body = e.read().decode('utf-8')
        print(f"❌ Failed to upload to Supabase (HTTP {e.code}): {error_body}")
        
        if e.code == 404:
             print("\nNote: HTTP 404 usually means the 'audit_logs' table does not exist in your Supabase project yet.")
             print("You may need to run the app once so the table is created, or manually create the 'audit_logs' table in Supabase.")
        elif e.code in (401, 403):
             print("\nNote: HTTP 401/403 usually means Row Level Security (RLS) is blocking the insert, or your API key is invalid.")
    except Exception as e:
        print(f"❌ Unknown error: {e}")

if __name__ == "__main__":
    send_dummy_data_to_supabase()
