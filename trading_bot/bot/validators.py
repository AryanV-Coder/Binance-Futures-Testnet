from __future__ import annotations

import logging
import math
from typing import Any, Optional

from bot.models import OrderRequest, OrderType

logger = logging.getLogger("trading_bot.validators")


class ValidationError(Exception):
    pass


def _get_filter(symbol_info: dict, filter_type: str) -> Optional[dict]:
    for f in symbol_info.get("filters", []):
        if f["filterType"] == filter_type:
            return f
    return None


def _round_step(value: float, step: float) -> float:
    if step <= 0:
        return value
    precision = max(0, int(round(-math.log10(step))))
    return round(math.floor(value / step) * step, precision)


def validate_symbol(symbol: str, exchange_info: Optional[dict] = None) -> str:
    if not symbol or not symbol.strip():
        raise ValidationError("Symbol cannot be empty.")

    normalized = symbol.strip().upper()

    if exchange_info and exchange_info.get("symbol") != normalized:
        raise ValidationError(
            f"Symbol '{normalized}' does not match exchange info "
            f"(expected '{exchange_info.get('symbol')}')."
        )

    logger.debug("Symbol validated: %s", normalized)
    return normalized


def validate_quantity(
    quantity: float,
    symbol_info: Optional[dict] = None,
) -> float:
    if quantity <= 0:
        raise ValidationError(f"Quantity must be positive, got {quantity}.")

    if not symbol_info:
        logger.debug("No exchange info — skipping LOT_SIZE validation.")
        return quantity

    lot_filter = _get_filter(symbol_info, "LOT_SIZE")
    if not lot_filter:
        logger.debug("No LOT_SIZE filter found — skipping quantity validation.")
        return quantity

    min_qty = float(lot_filter.get("minQty", 0))
    max_qty = float(lot_filter.get("maxQty", float("inf")))
    step_size = float(lot_filter.get("stepSize", 0))

    if quantity < min_qty:
        raise ValidationError(
            f"Quantity {quantity} is below minimum {min_qty} for this symbol."
        )
    if quantity > max_qty:
        raise ValidationError(
            f"Quantity {quantity} exceeds maximum {max_qty} for this symbol."
        )

    adjusted = _round_step(quantity, step_size)
    if adjusted != quantity:
        logger.info(
            "Quantity adjusted from %s to %s (step size: %s)",
            quantity,
            adjusted,
            step_size,
        )
    return adjusted


def validate_price(
    price: float,
    symbol_info: Optional[dict] = None,
) -> float:
    if price <= 0:
        raise ValidationError(f"Price must be positive, got {price}.")

    if not symbol_info:
        return price

    price_filter = _get_filter(symbol_info, "PRICE_FILTER")
    if not price_filter:
        return price

    min_price = float(price_filter.get("minPrice", 0))
    max_price = float(price_filter.get("maxPrice", float("inf")))
    tick_size = float(price_filter.get("tickSize", 0))

    if min_price > 0 and price < min_price:
        raise ValidationError(
            f"Price {price} is below minimum {min_price} for this symbol."
        )
    if max_price > 0 and price > max_price:
        raise ValidationError(
            f"Price {price} exceeds maximum {max_price} for this symbol."
        )

    if tick_size > 0:
        adjusted = _round_step(price, tick_size)
        if adjusted != price:
            logger.info(
                "Price adjusted from %s to %s (tick size: %s)",
                price,
                adjusted,
                tick_size,
            )
            return adjusted

    return price


def validate_order_request(
    order: OrderRequest,
    symbol_info: Optional[dict] = None,
) -> OrderRequest:
    logger.info("Validating order: %s %s %s", order.order_type.value, order.side.value, order.symbol)

    order.symbol = validate_symbol(order.symbol, symbol_info)

    order.quantity = validate_quantity(order.quantity, symbol_info)

    if order.order_type == OrderType.LIMIT:
        if order.price is None:
            raise ValidationError("Price is required for LIMIT orders.")
        order.price = validate_price(order.price, symbol_info)

    if order.order_type == OrderType.STOP_LIMIT:
        if order.stop_price is None:
            raise ValidationError("Stop price is required for STOP_LIMIT orders.")
        order.stop_price = validate_price(order.stop_price, symbol_info)

        if order.price is not None:
            order.price = validate_price(order.price, symbol_info)

    logger.info("Order validated successfully.")
    return order
