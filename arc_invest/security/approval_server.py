import threading
import time
from flask import Flask, request, jsonify
from config.settings import APPROVAL_SERVER_PORT
from core.audit_log import log_action
from security.token_manager import generate_token

app = Flask(__name__)
_pending_approvals: dict = {}
_lock = threading.Lock()

def register_pending(trade_id: str, action: dict) -> None:
    with _lock:
        _pending_approvals[trade_id] = {
            "status": "pending", "action": action,
            "token": None, "created_at": time.time(),
        }

def get_approval_status(trade_id: str) -> dict:
    with _lock:
        return _pending_approvals.get(trade_id, {"status": "not_found"})

@app.route("/callback", methods=["POST"])
def pushover_callback():
    data     = request.form
    trade_id = data.get("custom_id", "")
    action   = data.get("action", "")
    if not trade_id or trade_id not in _pending_approvals:
        return jsonify({"status": "unknown_trade"}), 404
    with _lock:
        if action == "approve":
            token = generate_token(trade_id, _pending_approvals[trade_id]["action"])
            _pending_approvals[trade_id]["status"] = "approved"
            _pending_approvals[trade_id]["token"]  = token
            log_action("APPROVAL", trade_id, "User approved via phone")
        elif action == "reject":
            _pending_approvals[trade_id]["status"] = "rejected"
            log_action("REJECTION", trade_id, "User rejected via phone")
        elif action == "info":
            _pending_approvals[trade_id]["status"] = "info_requested"
            log_action("INFO_REQUEST", trade_id, "User requested more info")
    return jsonify({"status": "ok"}), 200

def run_server():
    thread = threading.Thread(
        target=lambda: app.run(
            host="127.0.0.1", port=APPROVAL_SERVER_PORT,
            debug=False, use_reloader=False,
        ),
        daemon=True,
    )
    thread.start()
    print(f"  [approval_server] Listening on port {APPROVAL_SERVER_PORT}")
    return thread
