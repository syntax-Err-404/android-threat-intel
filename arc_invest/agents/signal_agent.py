import uuid
from config.buckets import BUCKETS, REBALANCE_THRESHOLD_PCT
from config.settings import SCORE_WEIGHTS, MIN_SCORE_TO_NOTIFY, VIX_PAUSE_THRESHOLD
from core.audit_log import log_action

def _score_sentiment(headlines: list[str]) -> float:
    if not headlines:
        return 50.0
    try:
        from transformers import pipeline
        pipe   = pipeline("text-classification", model="ProsusAI/finbert", top_k=None)
        scores = []
        for h in headlines[:10]:
            for item in pipe(h[:512])[0]:
                if item["label"] == "positive":   scores.append(item["score"] * 100)
                elif item["label"] == "negative":  scores.append((1 - item["score"]) * 100)
        return round(sum(scores) / len(scores), 1) if scores else 50.0
    except Exception as e:
        log_action("SIGNAL_ERROR", "signal_agent", f"FinBERT error: {e}")
        return 50.0

def _score_momentum(price_data: dict) -> float:
    if not price_data: return 50.0
    return round(max(0, min(100, 50 + price_data.get("change_pct", 0) * 10)), 1)

def _score_volatility(price_data: dict, vix: float) -> float:
    if not price_data: return 50.0
    close = price_data.get("close", 1)
    rng   = (price_data.get("high", close) - price_data.get("low", close)) / close * 100
    return round(max(0, 100 - rng * 20) * 0.7 + max(0, 100 - (vix or 20) * 2) * 0.3, 1)

def _risk_score(sentiment, momentum, volatility, win_rate) -> int:
    w = SCORE_WEIGHTS
    return round(max(0, min(100,
        sentiment * w["sentiment"] + momentum * w["momentum"] +
        volatility * w["volatility"] + win_rate * w["win_rate"]
    )))

class SignalAgent:
    def __init__(self):
        log_action("AGENT_START", "signal_agent", "Signal agent initialized")

    def run(self, data: dict, holdings: dict, total_value: float) -> list[dict]:
        print("  [signal_agent] Analyzing market signals...")
        prices, vix, headlines = data["prices"], data.get("vix", 20), data["headlines"]
        if vix and vix > VIX_PAUSE_THRESHOLD:
            log_action("VOLATILITY_GATE", "signal_agent", f"VIX {vix} — no signals")
            return []
        recs = []
        for name, bucket in BUCKETS.items():
            ticker      = bucket["ticker"]
            holding_val = holdings.get(ticker, {}).get("market_value", 0)
            current_pct = (holding_val / total_value * 100) if total_value else 0
            drift       = current_pct - bucket["target_pct"]
            if abs(drift) < REBALANCE_THRESHOLD_PCT or not prices.get(ticker):
                continue
            sent = _score_sentiment(headlines.get(ticker, []))
            mom  = _score_momentum(prices[ticker])
            vol  = _score_volatility(prices[ticker], vix)
            score = _risk_score(sent, mom, vol, 61.0)
            if score < MIN_SCORE_TO_NOTIFY:
                continue
            trade_usd = round(abs(drift) / 100 * total_value, 2)
            recs.append({
                "trade_id": str(uuid.uuid4())[:8], "ticker": ticker, "bucket": name,
                "action": "sell" if drift > 0 else "buy", "trade_usd": trade_usd,
                "score": score,
                "score_components": {"sentiment": sent, "momentum": mom, "volatility": vol, "win_rate": 61.0},
                "potential_gain": round(trade_usd * abs((mom - 50) / 100) * 0.6, 2),
                "max_loss": round(trade_usd * 0.15, 2),
                "confidence_pct": round((score / 100) * 85 + 15),
                "reason": f"{'Sell' if drift > 0 else 'Buy'} {ticker}: drifted {abs(drift):.1f}% from target.",
                "vix": vix,
            })
        return sorted(recs, key=lambda r: r["score"], reverse=True)
