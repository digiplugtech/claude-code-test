import os
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest, LimitOrderRequest, GetOrdersRequest
from alpaca.trading.enums import OrderSide, TimeInForce, QueryOrderStatus
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockLatestQuoteRequest, StockBarsRequest
from alpaca.data.timeframe import TimeFrame


def get_trading_client() -> TradingClient:
    api_key = os.getenv("ALPACA_API_KEY")
    secret_key = os.getenv("ALPACA_SECRET_KEY")
    paper = os.getenv("ALPACA_PAPER", "true").lower() == "true"
    return TradingClient(api_key, secret_key, paper=paper)


def get_data_client() -> StockHistoricalDataClient:
    api_key = os.getenv("ALPACA_API_KEY")
    secret_key = os.getenv("ALPACA_SECRET_KEY")
    return StockHistoricalDataClient(api_key, secret_key)


def get_account() -> dict:
    client = get_trading_client()
    account = client.get_account()
    return {
        "id": str(account.id),
        "cash": float(account.cash),
        "portfolio_value": float(account.portfolio_value),
        "buying_power": float(account.buying_power),
        "equity": float(account.equity),
        "currency": account.currency,
        "status": account.status,
    }


def get_positions() -> list:
    client = get_trading_client()
    positions = client.get_all_positions()
    return [
        {
            "symbol": p.symbol,
            "qty": float(p.qty),
            "avg_entry_price": float(p.avg_entry_price),
            "market_value": float(p.market_value),
            "unrealized_pl": float(p.unrealized_pl),
            "unrealized_plpc": float(p.unrealized_plpc),
            "side": p.side,
        }
        for p in positions
    ]


def place_market_order(symbol: str, qty: float, side: str) -> dict:
    client = get_trading_client()
    order_side = OrderSide.BUY if side.lower() == "buy" else OrderSide.SELL
    request = MarketOrderRequest(
        symbol=symbol.upper(),
        qty=qty,
        side=order_side,
        time_in_force=TimeInForce.DAY,
    )
    order = client.submit_order(request)
    return {
        "id": str(order.id),
        "symbol": order.symbol,
        "qty": float(order.qty),
        "side": str(order.side),
        "type": str(order.type),
        "status": str(order.status),
        "submitted_at": str(order.submitted_at),
    }


def place_limit_order(symbol: str, qty: float, side: str, limit_price: float) -> dict:
    client = get_trading_client()
    order_side = OrderSide.BUY if side.lower() == "buy" else OrderSide.SELL
    request = LimitOrderRequest(
        symbol=symbol.upper(),
        qty=qty,
        side=order_side,
        time_in_force=TimeInForce.DAY,
        limit_price=limit_price,
    )
    order = client.submit_order(request)
    return {
        "id": str(order.id),
        "symbol": order.symbol,
        "qty": float(order.qty),
        "side": str(order.side),
        "type": str(order.type),
        "limit_price": float(order.limit_price),
        "status": str(order.status),
        "submitted_at": str(order.submitted_at),
    }


def get_orders(status: str = "open") -> list:
    client = get_trading_client()
    query_status = QueryOrderStatus.OPEN if status == "open" else QueryOrderStatus.CLOSED
    request = GetOrdersRequest(status=query_status)
    orders = client.get_orders(filter=request)
    return [
        {
            "id": str(o.id),
            "symbol": o.symbol,
            "qty": float(o.qty),
            "side": str(o.side),
            "type": str(o.type),
            "status": str(o.status),
            "submitted_at": str(o.submitted_at),
        }
        for o in orders
    ]


def cancel_order(order_id: str) -> dict:
    client = get_trading_client()
    client.cancel_order_by_id(order_id)
    return {"cancelled": order_id}


def get_latest_quote(symbol: str) -> dict:
    client = get_data_client()
    request = StockLatestQuoteRequest(symbol_or_symbols=symbol.upper())
    quote = client.get_stock_latest_quote(request)[symbol.upper()]
    return {
        "symbol": symbol.upper(),
        "ask_price": float(quote.ask_price),
        "bid_price": float(quote.bid_price),
        "ask_size": float(quote.ask_size),
        "bid_size": float(quote.bid_size),
    }
