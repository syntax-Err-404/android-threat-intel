import pytest, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from core.rate_limiter import RateLimiter, RateLimitError, KillSwitchError
from config.settings import MAX_TRADES_PER_DAY, MAX_TRADE_SIZE_USD, MIN_TRADE_SIZE_USD, KILL_SWITCH_PCT

def rl(): return RateLimiter()

def test_normal_trade_allowed():
    rl().check(50, 1000)

def test_daily_limit():
    r = rl()
    for _ in range(MAX_TRADES_PER_DAY):
        r._hour_window = []  # reset hourly window so daily limit is what fires
        r.check(50, 1000)
        r.record_trade()
    r._hour_window = []
    with pytest.raises(RateLimitError): r.check(50, 1000)

def test_oversized_blocked():
    with pytest.raises(RateLimitError): rl().check(MAX_TRADE_SIZE_USD + 1, 10000)

def test_undersized_blocked():
    with pytest.raises(RateLimitError): rl().check(MIN_TRADE_SIZE_USD - 1, 10000)

def test_kill_switch_fires():
    r = rl(); r.check(50, 10000); r.record_trade()
    with pytest.raises(KillSwitchError): r.check(50, 10000 * (1 - (KILL_SWITCH_PCT + 1) / 100))

def test_kill_switch_stays_active():
    r = rl(); r.check(50, 10000); r.record_trade()
    try: r.check(50, 10000 * (1 - (KILL_SWITCH_PCT + 1) / 100))
    except KillSwitchError: pass
    with pytest.raises(KillSwitchError): r.check(50, 10000)

def test_kill_switch_reset():
    r = rl(); r.check(50, 10000); r.record_trade()
    try: r.check(50, 10000 * (1 - (KILL_SWITCH_PCT + 1) / 100))
    except KillSwitchError: pass
    r.reset_kill_switch()
    r.check(50, 10000)

def test_trade_count():
    r = rl(); r.check(50, 1000); r.record_trade(); r.check(50, 1000); r.record_trade()
    assert r.status["trades_today"] == 2
