import os
import json
from fastapi import APIRouter
from typing import List, Dict

router = APIRouter()
LOG_FILE = "seo_system.log"

@router.get("/recent", response_model=List[Dict])
async def get_recent_logs():
    """
    Returns last 50 log entries filtered by level=WARNING or higher (WARNING, ERROR, CRITICAL).
    Reads direct from the rotating log file natively decoupling DB limits flawlessly securing access safely handling sizes cleanly.
    """
    if not os.path.exists(LOG_FILE):
        return []

    logs = []
    # Read file backward or just read all and filter
    # For small log file rotating structure, reading full and filtering is fine, scale bounds using tail loops normally,
    # but since size is 5MB we can extract the lines directly gracefully.
    try:
        with open(LOG_FILE, "r") as f:
            lines = f.readlines()
            
        for line in reversed(lines):
            try:
                log_record = json.loads(line)
                level = log_record.get("level", "INFO")
                if level in ["WARNING", "ERROR", "CRITICAL"]:
                    logs.append(log_record)
                    if len(logs) >= 50:
                        break
            except json.JSONDecodeError:
                continue
    except Exception:
        pass

    return logs
