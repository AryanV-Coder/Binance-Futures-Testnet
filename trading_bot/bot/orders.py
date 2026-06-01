from __future__ import annotations

import logging
from typing import Optional

from bot.client import BinanceClientError, BinanceTestnetClient
from bot.models import OrderRequest, OrderResponse
from bot.validators import ValidationError, validate_order_request

logger = logging.getLogger("trading_bot.orders")


class OrderExecutionError(Exception):
    pass


def execute_order(
    client: BinanceTestnetClient,
    order: OrderRequest,
    skip_validation: bool = False,
) -> OrderResponse:
    symbol_info: Optional[dict] = None

    if not skip_validation:
        try:
            symbol_info = client.get_exchange_info(order.symbol)
        except BinanceClientError as exc:
            logger.warning(
                "Could not fetch exchange info for %s: %s. "
                "Proceeding with basic validation only.",
                order.symbol,
                exc,
            )

    try:
        order = validate_order_request(order, symbol_info)
    except ValidationError:
        raise

    try:
        response = client.place_order(order)
    except BinanceClientError as exc:
        raise OrderExecutionError(
            f"Failed to place {order.order_type.value} {order.side.value} order "
            f"for {order.symbol}: {exc}"
        ) from exc

    _log_result(order, response)
    return response


def _log_result(order: OrderRequest, response: OrderResponse) -> None:
    if response.status in ("FILLED", "NEW", "PARTIALLY_FILLED"):
        logger.info(
            "Order %s: %s %s %s — status=%s, filled=%s/%s, avgPrice=%s",
            response.order_id,
            response.side,
            response.order_type,
            response.symbol,
            response.status,
            response.executed_qty,
            response.orig_qty,
            response.avg_price,
        )
    else:
        logger.warning(
            "Order %s returned unexpected status: %s (raw: %s)",
            response.order_id,
            response.status,
            response.raw,
        )
