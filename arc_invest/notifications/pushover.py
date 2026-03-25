import requests
from security.secrets import pushover_user_key, pushover_app_token
from core.audit_log import log_action
from config.settings import APPROVAL_TIMEOUT_HOURS

PUSHOVER_API = "https://api.pushover.net/1/messages.json"

def _send(title, message, priority=0, sound="pushover", callback=None, custom_id=None):
    payload = {"token": pushover_app_token(), "user": pushover_user_key(),
               "title": title, "message": message, "priority": priority, "sound": sound}
    if callback:  payload["callback"]  = callback
    if custom_id: payload["custom_id"] = custom_id
    try:
        requests.post(PUSHOVER_API, data=payload, timeout=10).raise_for_status()
        return True
    except Exception:
        return False

def send_recommendation(summary: dict, trade_id: str) -> bool:
    message = (
        f"{summary['body']}\n\n"
        f"Score: {summary['score']}/100 — {summary['verdict']}\n"
        f"Potential gain: +${summary['potential_gain']:.2f}  |  Max loss: -${summary['max_loss']:.2f}\n"
        f"Confidence: {summary['confidence_pct']}%  |  Trade size: ${summary['trade_usd']:.2f}\n"
        f"Expires in {APPROVAL_TIMEOUT_HOURS}h"
    )
    ok = _send(summary["title"], message, callback="http://localhost:8765/callback", custom_id=trade_id)
    if ok: log_action("NOTIFICATION_SENT", trade_id, f"Score: {summary['score']}")
    return ok

def send_execution_confirmation(result: dict) -> bool:
    if not result.get("success"): return False
    return _send(
        f"Trade executed — {result['ticker']}",
        f"{result['action'].upper()} {result['quantity']:.4f} {result['ticker']}\n"
        f"Price: ${result['price']:.2f}  |  Total: ${result['total']:.2f}",
        sound="magic"
    )

def send_kill_switch_alert(reason: str) -> bool:
    return _send("KILL SWITCH ACTIVATED",
                 f"All trading halted.\n\n{reason}\n\nOpen the app to review.",
                 priority=1, sound="siren")

def send_more_info(recommendation: dict) -> bool:
    c = recommendation.get("score_components", {})
    def explain(label, s):
        w = "strong" if s >= 70 else "moderate" if s >= 50 else "weak"
        return f"{label}: {w} ({s:.0f}/100)"
    message = (
        f"Full breakdown — {recommendation.get('ticker')}:\n\n"
        f"{explain('Sentiment', c.get('sentiment', 50))}\n"
        f"{explain('Momentum', c.get('momentum', 50))}\n"
        f"{explain('Low volatility', c.get('volatility', 50))}\n"
        f"{explain('Win rate', c.get('win_rate', 50))}\n\n"
        f"Overall: {recommendation.get('score')}/100\n"
        f"Notification still active — Approve or Reject."
    )
    return _send(f"Signal detail — {recommendation.get('ticker')}", message, sound="none")

def send_weekly_digest(digest: dict) -> bool:
    pv    = digest.get("portfolio_value", 0)
    start = digest.get("starting_value", 0)
    gain  = pv - start
    pct   = (gain / start * 100) if start else 0
    message = (
        f"Portfolio: ${pv:,.2f}  ({'+' if gain >= 0 else ''}{gain:,.2f}, "
        f"{'+' if pct >= 0 else ''}{pct:.1f}% all-time)\n\n"
        f"Trades executed: {digest.get('trades_executed', 0)}\n"
        f"Blocked: {digest.get('trades_blocked', 0)}  |  You rejected: {digest.get('user_rejections', 0)}\n\n"
        f"{digest.get('narrative', '')}"
    )
    return _send("Your weekly portfolio digest", message, sound="none")
