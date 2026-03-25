from security.token_manager import validate_token
from security.secrets import alpaca_api_key, alpaca_secret_key, trading_mode
from core.rate_limiter import rate_limiter
from core.audit_log import log_action
from core import portfolio
from config.settings import PAPER_TRADING

class ExecutionAgent:
    def __init__(self):
        self._mode = trading_mode()
        from alpaca.trading.client import TradingClient
        self._client = TradingClient(
            api_key=alpaca_api_key(), secret_key=alpaca_secret_key(),
            paper=(self._mode == "paper" or PAPER_TRADING),
        )

    def execute(self, recommendation: dict, token: str) -> dict:
        trade_id  = recommendation["trade_id"]
        ticker    = recommendation["ticker"]
        action    = recommendation["action"]
        trade_usd = recommendation["trade_usd"]

        valid, _ = validate_token(token, trade_id)
        if not valid:
            return {"success": False, "reason": "Invalid or expired approval token"}

        try:
            account = self._client.get_account()
            rate_limiter.check(trade_usd, float(account.portfolio_value))
        except Exception as e:
            return {"success": False, "reason": str(e)}

        try:
            price    = self._get_price(ticker)
            quantity = round(trade_usd / price, 4)
        except Exception as e:
            return {"success": False, "reason": f"Price lookup failed: {e}"}

        try:
            from alpaca.trading.requests import MarketOrderRequest
            from alpaca.trading.enums import OrderSide, TimeInForce
            order = self._client.submit_order(MarketOrderRequest(
                symbol=ticker, qty=quantity,
                side=OrderSide.BUY if action == "buy" else OrderSide.SELL,
                time_in_force=TimeInForce.DAY,
            ))
            rate_limiter.record_trade()
            portfolio.record_trade(trade_id, ticker, action, quantity, price, self._mode)
            log_action("TRADE_EXECUTED", trade_id, f"{action.upper()} {quantity} {ticker} at ${price:.2f}")
            return {"success": True, "order_id": str(order.id), "ticker": ticker,
                    "action": action, "quantity": quantity, "price": price,
                    "total": round(quantity * price, 2)}
        except Exception as e:
            return {"success": False, "reason": f"Order failed: {e}"}

    def _get_price(self, ticker: str) -> float:
        from alpaca.data.historical import StockHistoricalDataClient
        from alpaca.data.requests import StockLatestQuoteRequest
        client = StockHistoricalDataClient(alpaca_api_key(), alpaca_secret_key())
        quote  = client.get_stock_latest_quote(StockLatestQuoteRequest(symbol_or_symbols=ticker))
        return float(quote[ticker].ask_price)

    def get_holdings(self) -> dict:
        try:
            return {p.symbol: {"qty": float(p.qty), "market_value": float(p.market_value),
                               "avg_cost": float(p.avg_entry_price),
                               "unrealized_pl": float(p.unrealized_pl)}
                    for p in self._client.get_all_positions()}
        except Exception:
            return {}

    def get_portfolio_value(self) -> float:
        try:
            return float(self._client.get_account().portfolio_value)
        except Exception:
            return 0.0
