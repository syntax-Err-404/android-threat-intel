import sqlite3
import json
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("data/portfolio.db")

def _get_conn():
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with _get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL, total_value REAL NOT NULL,
                holdings TEXT NOT NULL, bucket_pcts TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL, trade_id TEXT NOT NULL,
                ticker TEXT NOT NULL, action TEXT NOT NULL,
                quantity REAL NOT NULL, price REAL NOT NULL,
                total_usd REAL NOT NULL, mode TEXT NOT NULL
            );
        """)

def save_snapshot(total_value: float, holdings: dict, bucket_pcts: dict):
    with _get_conn() as conn:
        conn.execute(
            "INSERT INTO snapshots (ts, total_value, holdings, bucket_pcts) VALUES (?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(), total_value,
             json.dumps(holdings), json.dumps(bucket_pcts)),
        )

def record_trade(trade_id, ticker, action, quantity, price, mode):
    with _get_conn() as conn:
        conn.execute(
            "INSERT INTO trades (ts,trade_id,ticker,action,quantity,price,total_usd,mode) VALUES (?,?,?,?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(), trade_id, ticker, action,
             quantity, price, round(quantity * price, 2), mode),
        )

def get_latest_snapshot() -> dict | None:
    with _get_conn() as conn:
        row = conn.execute("SELECT * FROM snapshots ORDER BY id DESC LIMIT 1").fetchone()
    if not row:
        return None
    return {
        "ts": row["ts"], "total_value": row["total_value"],
        "holdings": json.loads(row["holdings"]),
        "bucket_pcts": json.loads(row["bucket_pcts"]),
    }

def get_starting_value() -> float:
    with _get_conn() as conn:
        row = conn.execute("SELECT total_value FROM snapshots ORDER BY id ASC LIMIT 1").fetchone()
    return row["total_value"] if row else 0.0
