BUCKETS = {
    "growth": {
        "label":       "US large-cap growth",
        "ticker":      "VOO",
        "target_pct":  40,
        "description": "Tracks the S&P 500. Core of the portfolio.",
    },
    "small_cap": {
        "label":       "US small-cap",
        "ticker":      "VB",
        "target_pct":  20,
        "description": "Higher growth potential, more volatility.",
    },
    "intl": {
        "label":       "International",
        "ticker":      "VXUS",
        "target_pct":  20,
        "description": "Non-US markets. Diversifies geographic risk.",
    },
    "bonds": {
        "label":       "Bonds",
        "ticker":      "BND",
        "target_pct":  15,
        "description": "Stability and income. Increases in downturns.",
    },
    "stable": {
        "label":       "Cash / stable",
        "ticker":      "SHV",
        "target_pct":  5,
        "description": "Near-cash. Kill switch moves portfolio here.",
    },
}

_total = sum(b["target_pct"] for b in BUCKETS.values())
assert _total == 100, f"Bucket allocations must sum to 100, got {_total}"

REBALANCE_THRESHOLD_PCT = 5
KILL_SWITCH_BUCKET = "stable"
