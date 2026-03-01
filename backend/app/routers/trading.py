from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.trading import (
    cancel_order,
    get_account,
    get_latest_quote,
    get_orders,
    get_positions,
    place_limit_order,
    place_market_order,
)

router = APIRouter(prefix="/trading", tags=["trading"])


class MarketOrderRequest(BaseModel):
    symbol: str
    qty: float
    side: str  # "buy" or "sell"


class LimitOrderRequest(BaseModel):
    symbol: str
    qty: float
    side: str  # "buy" or "sell"
    limit_price: float


@router.get("/account")
def account():
    try:
        return get_account()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/positions")
def positions():
    try:
        return get_positions()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/orders")
def orders(status: str = "open"):
    try:
        return get_orders(status)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/orders/{order_id}")
def cancel(order_id: str):
    try:
        return cancel_order(order_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/orders/market")
def market_order(request: MarketOrderRequest):
    try:
        return place_market_order(request.symbol, request.qty, request.side)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/orders/limit")
def limit_order(request: LimitOrderRequest):
    try:
        return place_limit_order(request.symbol, request.qty, request.side, request.limit_price)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/quote/{symbol}")
def quote(symbol: str):
    try:
        return get_latest_quote(symbol)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
