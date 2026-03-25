import os
from pathlib import Path
from dotenv import load_dotenv

_env_path = Path(__file__).parent.parent / "config" / ".env"
load_dotenv(_env_path)

def get(key: str, required: bool = True) -> str:
    value = os.environ.get(key)
    if required and not value:
        raise EnvironmentError(f"\n\n  Missing required secret: {key}\n  Add it to config/.env\n")
    return value or ""

def alpaca_api_key()       -> str: return get("ALPACA_API_KEY")
def alpaca_secret_key()    -> str: return get("ALPACA_SECRET_KEY")
def alpaca_base_url()      -> str: return get("ALPACA_BASE_URL")
def polygon_api_key()      -> str: return get("POLYGON_API_KEY")
def pushover_user_key()    -> str: return get("PUSHOVER_USER_KEY")
def pushover_app_token()   -> str: return get("PUSHOVER_APP_TOKEN")
def token_signing_secret() -> str: return get("TOKEN_SIGNING_SECRET")
def trading_mode()         -> str: return get("TRADING_MODE", required=False) or "paper"

def validate_all() -> None:
    required_keys = [
        "ALPACA_API_KEY", "ALPACA_SECRET_KEY", "ALPACA_BASE_URL",
        "POLYGON_API_KEY", "PUSHOVER_USER_KEY", "PUSHOVER_APP_TOKEN",
        "TOKEN_SIGNING_SECRET",
    ]
    missing = [k for k in required_keys if not os.environ.get(k)]
    if missing:
        raise EnvironmentError(
            f"\n\n  Missing secrets in config/.env:\n"
            + "\n".join(f"    - {k}" for k in missing)
        )
    print("  [secrets] All secrets loaded OK")
