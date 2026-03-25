import os
import json
from datetime import datetime, timezone, timedelta
from config.settings import AUDIT_LOG_FILE

def _ensure_log_dir():
    os.makedirs(os.path.dirname(AUDIT_LOG_FILE), exist_ok=True)

def log_action(event_type: str, subject: str, message: str, data: dict = None) -> None:
    _ensure_log_dir()
    entry = {
        "ts":      datetime.now(timezone.utc).isoformat(),
        "event":   event_type,
        "subject": subject,
        "message": message,
    }
    if data:
        entry["data"] = data
    with open(AUDIT_LOG_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")

def read_recent(n: int = 50) -> list[dict]:
    _ensure_log_dir()
    if not os.path.exists(AUDIT_LOG_FILE):
        return []
    with open(AUDIT_LOG_FILE, "r") as f:
        lines = f.readlines()
    entries = []
    for line in lines[-n:]:
        try:
            entries.append(json.loads(line.strip()))
        except json.JSONDecodeError:
            pass
    return entries

def summarize_week() -> dict:
    cutoff     = datetime.now(timezone.utc) - timedelta(days=7)
    all_entries = read_recent(500)
    week = [e for e in all_entries if datetime.fromisoformat(e["ts"]) > cutoff]
    return {
        "trades_executed":   len([e for e in week if e["event"] == "TRADE_EXECUTED"]),
        "trades_blocked":    len([e for e in week if e["event"] == "RATE_LIMITER"]),
        "user_rejections":   len([e for e in week if e["event"] == "REJECTION"]),
        "kill_switch_fires": len([e for e in week if e["event"] == "KILL_SWITCH"]),
        "total_events":      len(week),
    }
