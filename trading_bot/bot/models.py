from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP_LIMIT = "STOP_MARKET"


class TimeInForce(str, Enum):
    GTC = "GTC"
    IOC = "IOC"
    FOK = "FOK"


@dataclass
class OrderRequest:
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    time_in_force: TimeInForce = TimeInForce.GTC

    def to_api_params(self) -> dict:
        params: dict = {
            "symbol": self.symbol.upper(),
            "side": self.side.value,
            "type": self.order_type.value,
            "quantity": self.quantity,
        }

        if self.order_type == OrderType.LIMIT:
            params["price"] = self.price
            params["timeInForce"] = self.time_in_force.value

        if self.order_type == OrderType.STOP_LIMIT:
            params["stopPrice"] = self.stop_price
            if self.price is not None:
                params["price"] = self.price

        return params


@dataclass
class OrderResponse:
    order_id: int
    symbol: str
    side: str
    order_type: str
    status: str
    orig_qty: str
    executed_qty: str
    avg_price: str
    price: str = "0"
    stop_price: str = "0"
    time_in_force: str = ""
    raw: dict = field(default_factory=dict)

    @classmethod
    def from_api_response(cls, data: dict) -> OrderResponse:
        return cls(
            order_id=data.get("orderId", 0),
            symbol=data.get("symbol", ""),
            side=data.get("side", ""),
            order_type=data.get("type", ""),
            status=data.get("status", ""),
            orig_qty=str(data.get("origQty", "0")),
            executed_qty=str(data.get("executedQty", "0")),
            avg_price=str(data.get("avgPrice", "0")),
            price=str(data.get("price", "0")),
            stop_price=str(data.get("stopPrice", "0")),
            time_in_force=data.get("timeInForce", ""),
            raw=data,
        )
