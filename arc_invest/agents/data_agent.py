import requests
from datetime import datetime, timedelta
from security.secrets import polygon_api_key
from core.audit_log import log_action
from config.buckets import BUCKETS

class DataAgent:
    def __init__(self):
        self._polygon_key = polygon_api_key()

    def fetch_prices(self) -> dict:
        prices = {}
        for bucket in BUCKETS.values():
            ticker = bucket["ticker"]
            try:
                url  = f"https://api.polygon.io/v2/aggs/ticker/{ticker}/prev?adjusted=true&apiKey={self._polygon_key}"
                data = requests.get(url, timeout=10).json()
                if data.get("resultsCount", 0) > 0:
                    r = data["results"][0]
                    prices[ticker] = {
                        "close": r["c"], "open": r["o"], "high": r["h"],
                        "low": r["l"], "volume": r["v"],
                        "change_pct": round((r["c"] - r["o"]) / r["o"] * 100, 2),
                    }
            except Exception as e:
                log_action("DATA_ERROR", "data_agent", f"Failed {ticker}: {e}")
                prices[ticker] = None
        return prices

    def fetch_vix(self) -> float | None:
        try:
            url  = f"https://api.polygon.io/v2/aggs/ticker/VXX/prev?adjusted=true&apiKey={self._polygon_key}"
            data = requests.get(url, timeout=10).json()
            if data.get("resultsCount", 0) > 0:
                return data["results"][0]["c"]
        except Exception:
            pass
        return None

    def fetch_news_headlines(self, ticker: str, limit: int = 20) -> list[str]:
        try:
            since = (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d")
            url   = (f"https://api.polygon.io/v2/reference/news"
                     f"?ticker={ticker}&limit={limit}&published_utc.gte={since}&apiKey={self._polygon_key}")
            data  = requests.get(url, timeout=10).json()
            return [item["title"] for item in data.get("results", [])]
        except Exception:
            return []

    def run(self) -> dict:
        print("  [data_agent] Fetching market data...")
        prices    = self.fetch_prices()
        vix       = self.fetch_vix()
        headlines = {b["ticker"]: self.fetch_news_headlines(b["ticker"]) for b in BUCKETS.values()}
        return {"prices": prices, "vix": vix, "headlines": headlines}
