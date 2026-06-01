from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Any, Optional
from urllib.parse import urlencode

import requests

from bot.models import OrderRequest, OrderResponse

logger = logging.getLogger("trading_bot.client")

BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    def __init__(self, message: str, code: Optional[int] = None, raw: Any = None):
        super().__init__(message)
        self.code = code
        self.raw = raw


class BinanceTestnetClient:
    def __init__(self, api_key: str, api_secret: str) -> None:
        logger.info("Connecting to Binance Futures Testnet...")
        self._api_key = api_key
        self._api_secret = api_secret
        self._session = requests.Session()
        self._session.headers.update({
            "X-MBX-APIKEY": self._api_key,
        })

        try:
            resp = self._request("GET", "/fapi/v1/ping")
            logger.info("Connected to Binance Futures Testnet successfully.")
        except Exception as exc:
            logger.error("Failed to connect to Binance Futures Testnet: %s", exc)
            raise BinanceClientError(f"Connection failed: {exc}") from exc

    def _sign(self, params: dict) -> dict:
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(self, method: str, path: str, signed: bool = False, params: Optional[dict] = None) -> Any:
        params = params or {}
        if signed:
            params = self._sign(params)

        url = BASE_URL + path
        logger.debug("API %s %s params=%s", method, path, params)

        try:
            if method == "GET":
                resp = self._session.get(url, params=params, timeout=10)
            elif method == "POST":
                resp = self._session.post(url, params=params, timeout=10)
            elif method == "DELETE":
                resp = self._session.delete(url, params=params, timeout=10)
            else:
                raise BinanceClientError(f"Unsupported HTTP method: {method}")

            data = resp.json()
            logger.debug("API response [%s]: %s", resp.status_code, data)

            if resp.status_code >= 400:
                code = data.get("code", resp.status_code)
                msg = data.get("msg", str(data))
                raise BinanceClientError(f"API error: {msg}", code=code, raw=data)

            return data

        except requests.exceptions.RequestException as exc:
            logger.error("Network error: %s", exc)
            raise BinanceClientError(f"Network error: {exc}") from exc

    def get_exchange_info(self, symbol: Optional[str] = None) -> dict:
        logger.debug("Fetching exchange info (symbol=%s)", symbol)
        info = self._request("GET", "/fapi/v1/exchangeInfo")

        if symbol:
            symbol_upper = symbol.upper()
            for s in info.get("symbols", []):
                if s["symbol"] == symbol_upper:
                    logger.debug("Exchange info for %s: %s", symbol_upper, s)
                    return s
            raise BinanceClientError(
                f"Symbol '{symbol_upper}' not found on Futures Testnet."
            )

        return info

    def place_order(self, order: OrderRequest) -> OrderResponse:
        params = order.to_api_params()
        logger.info(
            "Placing %s %s order: symbol=%s qty=%s price=%s stop=%s",
            order.side.value,
            order.order_type.value,
            order.symbol,
            order.quantity,
            order.price,
            order.stop_price,
        )
        logger.debug("API params: %s", params)

        try:
            response = self._request("POST", "/fapi/v1/order", signed=True, params=params)
            logger.info("Order placed successfully: orderId=%s", response.get("orderId"))
            logger.debug("Full API response: %s", response)
            return OrderResponse.from_api_response(response)
        except BinanceClientError:
            raise
        except Exception as exc:
            logger.error("Unexpected error placing order: %s", exc, exc_info=True)
            raise BinanceClientError(f"Unexpected error: {exc}") from exc

    def get_account_balance(self) -> list[dict]:
        try:
            balances = self._request("GET", "/fapi/v2/balance", signed=True)
            non_zero = [
                b for b in balances
                if float(b.get("balance", 0)) != 0
            ]
            return non_zero
        except BinanceClientError as exc:
            logger.warning("Could not fetch account balance: %s", exc)
            return []
