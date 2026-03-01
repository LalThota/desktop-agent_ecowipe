import os
import sys
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Add the project root to sys.path so we can import app modules
sys.path.insert(0, str(Path(__file__).parent))

from app.core.audit_logger import audit_logger

def seed_database():
    print("Seeding database with dummy audit logs for the prototype...")
    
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
    
    # Generate 15 fake logs over the last 30 days
    for i in range(15):
        device = random.choice(devices)
        user = random.choice(users)
        result, error = random.choice(results)
        
        # Random time in the past 30 days
        days_ago = random.randint(0, 30)
        hours_ago = random.randint(0, 23)
        past_time = now - timedelta(days=days_ago, hours=hours_ago)
        
        # Duration between 5 minutes and 2 hours
        duration_sec = random.randint(300, 7200)
        
        # 1. Manually insert the row to bypass the strict datetime restrictions in `log()`
        # We need to construct the entry directly because audit_logger.log() forces `started_at` to use `datetime.now()`
        from app.models.audit_entry import AuditEntry
        from uuid import uuid4
        
        entry = AuditEntry(
            id=str(uuid4()),
            operation_type="SECURE_WIPE",
            result=result,
            device_serial=device["serial"],
            user_id=user,
            error_details=error,
            duration_seconds=float(duration_sec),
            started_at=past_time,
            completed_at=past_time + timedelta(seconds=duration_sec),
        )
        
        # Commit using the audit_logger's internal session maker
        with audit_logger._Session() as session:
            session.add(entry.to_db())
            session.commit()
            
    print("✅ Successfully injected 15 audit logs into the local SQLite database.")

if __name__ == "__main__":
    seed_database()
