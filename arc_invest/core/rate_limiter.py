import time
from datetime import datetime, date
from config.settings import (
    MAX_TRADES_PER_DAY, MAX_TRADES_PER_HOUR,
    MAX_TRADE_SIZE_USD, MIN_TRADE_SIZE_USD, KILL_SWITCH_PCT,
)
from core.audit_log import log_action

class RateLimitError(Exception): pass
class KillSwitchError(Exception): pass

class RateLimiter:
    def __init__(self):
        self._trades_today = 0
        self._today_date   = date.today()
        self._hour_window  = []
        self._killed       = False
        self._peak_value   = 0.0

    def _reset_if_new_day(self):
        if date.today() != self._today_date:
            self._trades_today = 0
            self._today_date   = date.today()
            self._hour_window  = []

    def _prune_hour_window(self):
        cutoff = time.time() - 3600
        self._hour_window = [t for t in self._hour_window if t > cutoff]

    def check(self, trade_size_usd: float, portfolio_value: float) -> None:
        self._reset_if_new_day()
        self._prune_hour_window()
        if self._killed:
            raise KillSwitchError("Kill switch is active. Trading halted.")
        if portfolio_value > self._peak_value:
            self._peak_value = portfolio_value
        if self._peak_value > 0:
            drawdown = (self._peak_value - portfolio_value) / self._peak_value * 100
            if drawdown >= KILL_SWITCH_PCT:
                self._killed = True
                log_action("KILL_SWITCH", "system", f"Fired — down {drawdown:.1f}% from peak")
                raise KillSwitchError(f"Kill switch fired: portfolio down {drawdown:.1f}% from peak.")
        if self._trades_today >= MAX_TRADES_PER_DAY:
            raise RateLimitError(f"Daily limit reached ({self._trades_today}/{MAX_TRADES_PER_DAY}).")
        if len(self._hour_window) >= MAX_TRADES_PER_HOUR:
            raise RateLimitError(f"Hourly limit reached ({len(self._hour_window)}/{MAX_TRADES_PER_HOUR}).")
        if trade_size_usd > MAX_TRADE_SIZE_USD:
            raise RateLimitError(f"Trade size ${trade_size_usd:.2f} exceeds max ${MAX_TRADE_SIZE_USD}.")
        if trade_size_usd < MIN_TRADE_SIZE_USD:
            raise RateLimitError(f"Trade size ${trade_size_usd:.2f} below minimum ${MIN_TRADE_SIZE_USD}.")

    def record_trade(self) -> None:
        self._trades_today += 1
        self._hour_window.append(time.time())

    def reset_kill_switch(self) -> None:
        self._killed     = False
        self._peak_value = 0.0
        log_action("KILL_SWITCH_RESET", "system", "Kill switch manually reset")

    @property
    def status(self) -> dict:
        self._reset_if_new_day()
        self._prune_hour_window()
        return {
            "trades_today":       self._trades_today,
            "trades_this_hour":   len(self._hour_window),
            "daily_limit":        MAX_TRADES_PER_DAY,
            "hourly_limit":       MAX_TRADES_PER_HOUR,
            "kill_switch_active": self._killed,
            "peak_value":         self._peak_value,
        }

rate_limiter = RateLimiter()
