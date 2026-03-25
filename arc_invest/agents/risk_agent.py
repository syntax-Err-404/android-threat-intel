from config.settings import MAX_TRADE_SIZE_USD, MIN_TRADE_SIZE_USD, VIX_PAUSE_THRESHOLD
from core.rate_limiter import rate_limiter
from core.audit_log import log_action

class RiskAgent:
    def __init__(self):
        log_action("AGENT_START", "risk_agent", "Risk agent initialized")

    def review(self, rec: dict, portfolio_value: float) -> tuple[bool, str]:
        trade_id  = rec.get("trade_id", "unknown")
        checks = [
            self._check_trade_size(rec.get("trade_usd", 0)),
            self._check_volatility(rec.get("vix", 20)),
            self._check_rate_limits(rec.get("trade_usd", 0), portfolio_value),
            self._check_score(rec.get("score", 0)),
        ]
        for passed, reason in checks:
            if not passed:
                log_action("RISK_BLOCK", trade_id, f"{rec.get('ticker')} blocked: {reason}")
                return False, reason
        log_action("RISK_CLEARED", trade_id, f"{rec.get('ticker')} cleared (score: {rec.get('score')})")
        return True, ""

    def _check_trade_size(self, usd):
        if usd > MAX_TRADE_SIZE_USD: return False, f"${usd:.2f} exceeds max ${MAX_TRADE_SIZE_USD}"
        if usd < MIN_TRADE_SIZE_USD: return False, f"${usd:.2f} below min ${MIN_TRADE_SIZE_USD}"
        return True, ""

    def _check_volatility(self, vix):
        if vix and vix > VIX_PAUSE_THRESHOLD: return False, f"VIX {vix:.1f} above threshold"
        return True, ""

    def _check_rate_limits(self, usd, portfolio_value):
        try:
            rate_limiter.check(usd, portfolio_value)
            return True, ""
        except Exception as e:
            return False, str(e)

    def _check_score(self, score):
        from config.settings import MIN_SCORE_TO_NOTIFY
        if score < MIN_SCORE_TO_NOTIFY: return False, f"Score {score} below minimum"
        return True, ""

    def generate_summary(self, rec: dict) -> dict:
        score   = rec.get("score", 0)
        verdict = "Strong opportunity" if score >= 70 else "Moderate opportunity" if score >= 50 else "Weak signal"
        return {
            "title": f"Trade recommendation ready — {verdict}",
            "body":  rec.get("reason", ""),
            "score": score, "verdict": verdict,
            "potential_gain": rec.get("potential_gain"),
            "max_loss": rec.get("max_loss"),
            "confidence_pct": rec.get("confidence_pct"),
            "trade_usd": rec.get("trade_usd"),
            "ticker": rec.get("ticker"),
            "action": rec.get("action"),
            "components": rec.get("score_components", {}),
        }
