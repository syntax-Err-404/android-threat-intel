import hmac
import hashlib
import time
import json
import base64
from config.settings import TOKEN_EXPIRY_MINUTES
from security.secrets import token_signing_secret

def _sign(payload: str) -> str:
    secret = token_signing_secret().encode()
    return hmac.new(secret, payload.encode(), hashlib.sha256).hexdigest()

def generate_token(trade_id: str, action: dict) -> str:
    payload = {
        "trade_id":   trade_id,
        "action":     action,
        "issued_at":  time.time(),
        "expires_at": time.time() + (TOKEN_EXPIRY_MINUTES * 60),
    }
    payload_b64 = base64.urlsafe_b64encode(
        json.dumps(payload, sort_keys=True).encode()
    ).decode()
    return f"{payload_b64}.{_sign(payload_b64)}"

def validate_token(token: str, expected_trade_id: str) -> tuple[bool, dict]:
    try:
        payload_b64, signature = token.split(".")
        if not hmac.compare_digest(signature, _sign(payload_b64)):
            return False, {}
        payload = json.loads(base64.urlsafe_b64decode(payload_b64.encode()).decode())
        if time.time() > payload["expires_at"]:
            return False, {}
        if payload["trade_id"] != expected_trade_id:
            return False, {}
        return True, payload["action"]
    except Exception:
        return False, {}
