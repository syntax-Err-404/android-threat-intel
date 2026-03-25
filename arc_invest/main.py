import sys, time, argparse, schedule
from datetime import datetime
from security.secrets import validate_all
from security.approval_server import run_server, register_pending, get_approval_status
from agents.data_agent import DataAgent
from agents.signal_agent import SignalAgent
from agents.risk_agent import RiskAgent
from agents.execution_agent import ExecutionAgent
from notifications.pushover import (send_recommendation, send_execution_confirmation,
    send_kill_switch_alert, send_more_info, send_weekly_digest)
from core.rate_limiter import rate_limiter, KillSwitchError
from core.audit_log import log_action, summarize_week
from core.portfolio import init_db, save_snapshot, get_starting_value
from config.settings import DAILY_RUN_TIME, WEEKLY_DIGEST_DAY, WEEKLY_DIGEST_TIME, APPROVAL_TIMEOUT_HOURS, PAPER_TRADING

def run_daily_analysis():
    print(f"\n{'='*50}\n  Arc Invest — {datetime.now().strftime('%Y-%m-%d %H:%M')}\n  Mode: {'PAPER' if PAPER_TRADING else 'LIVE'}\n{'='*50}\n")
    try:
        da = DataAgent(); sa = SignalAgent(); ra = RiskAgent(); ea = ExecutionAgent()
        holdings = ea.get_holdings()
        pv       = ea.get_portfolio_value()
        print(f"  Portfolio: ${pv:,.2f}")
        save_snapshot(pv, holdings, {})
        if rate_limiter.status["kill_switch_active"]:
            print("  Kill switch ACTIVE — skipping"); return
        market_data = da.run()
        recs        = sa.run(market_data, holdings, pv)
        if not recs:
            print("  No signals today"); return
        top = recs[0]
        cleared, reason = ra.review(top, pv)
        if not cleared:
            print(f"  Blocked: {reason}"); return
        summary = ra.generate_summary(top)
        register_pending(top["trade_id"], top)
        if not send_recommendation(summary, top["trade_id"]):
            print("  Notification failed"); return
        print(f"  Waiting for approval ({APPROVAL_TIMEOUT_HOURS}h timeout)...")
        _wait_for_approval(top, ea)
    except KillSwitchError as e:
        print(f"  KILL SWITCH: {e}"); send_kill_switch_alert(str(e))
    except Exception as e:
        log_action("ERROR", "orchestrator", str(e)); raise

def _wait_for_approval(rec, ea):
    trade_id = rec["trade_id"]
    deadline = time.time() + APPROVAL_TIMEOUT_HOURS * 3600
    while time.time() < deadline:
        status = get_approval_status(trade_id)
        if status["status"] == "approved":
            result = ea.execute(rec, status["token"])
            if result["success"]:
                print(f"  Executed: {result['action'].upper()} {result['ticker']} ${result['total']:.2f}")
                send_execution_confirmation(result)
            else:
                print(f"  Failed: {result['reason']}")
            return
        elif status["status"] == "rejected":
            print("  Rejected — no trade"); return
        elif status["status"] == "info_requested":
            send_more_info(rec)
            from security.approval_server import _pending_approvals, _lock
            with _lock: _pending_approvals[trade_id]["status"] = "pending"
        time.sleep(15)
    print(f"  Timed out — no trade")
    log_action("APPROVAL_TIMEOUT", trade_id, "No response")

def run_weekly_digest():
    ea = ExecutionAgent()
    pv = ea.get_portfolio_value()
    week = summarize_week()
    t, b, r = week["trades_executed"], week["trades_blocked"], week["user_rejections"]
    parts = []
    if t: parts.append(f"{t} trade{'s' if t!=1 else ''} executed")
    if r: parts.append(f"{r} rejected by you")
    if b: parts.append(f"{b} blocked by safety checks")
    narrative = ("This week: " + ", ".join(parts) + ".") if parts else "Markets quiet — no action."
    send_weekly_digest({"portfolio_value": pv, "starting_value": get_starting_value(),
                        "narrative": narrative, **week})

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["paper", "live"], default="paper")
    parser.add_argument("--run-now", action="store_true")
    args = parser.parse_args()
    if args.mode == "live" and PAPER_TRADING:
        print("Set PAPER_TRADING=False in config/settings.py first"); sys.exit(1)
    print("\n  Arc Invest starting up...")
    validate_all(); init_db(); run_server()
    if args.run_now:
        run_daily_analysis(); return
    schedule.every().day.at(DAILY_RUN_TIME).do(run_daily_analysis)
    schedule.every().__getattribute__(WEEKLY_DIGEST_DAY).at(WEEKLY_DIGEST_TIME).do(run_weekly_digest)
    print(f"  Scheduled: daily at {DAILY_RUN_TIME}, digest on {WEEKLY_DIGEST_DAY}s\n  Waiting...\n")
    while True:
        schedule.run_pending(); time.sleep(30)

if __name__ == "__main__":
    main()
