PAPER_TRADING = True

MAX_TRADES_PER_DAY   = 3
MAX_TRADES_PER_HOUR  = 2
MAX_TRADE_SIZE_USD   = 200
MIN_TRADE_SIZE_USD   = 10

KILL_SWITCH_PCT      = 8.0
TOKEN_EXPIRY_MINUTES = 10

MIN_SCORE_TO_NOTIFY  = 50
STRONG_SCORE         = 70
WEAK_SCORE           = 35

SCORE_WEIGHTS = {
    "sentiment":   0.30,
    "momentum":    0.25,
    "volatility":  0.25,
    "win_rate":    0.20,
}

VIX_PAUSE_THRESHOLD  = 25.0
APPROVAL_TIMEOUT_HOURS = 2
APPROVAL_SERVER_PORT   = 8765

DAILY_RUN_TIME        = "06:30"
WEEKLY_DIGEST_DAY     = "sunday"
WEEKLY_DIGEST_TIME    = "08:00"

LOG_DIR               = "logs"
AUDIT_LOG_FILE        = "logs/audit.log"
APP_LOG_FILE          = "logs/app.log"
