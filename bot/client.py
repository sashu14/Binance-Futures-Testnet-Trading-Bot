"""
Binance Futures Testnet REST API client.
Handles request signing, HTTP communication, and low-level error handling.
"""

import hashlib
import hmac
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot.client")

BASE_URL = "https://testnet.binancefuture.com"


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API Error [{code}]: {message}")


class NetworkError(Exception):
    """Raised for network-related failures (timeouts, connection errors)."""


class BinanceFuturesClient:
    """
    Lightweight wrapper around the Binance USDT-M Futures REST API (Testnet).

    Handles HMAC-SHA256 request signing, retries are left to the caller.
    """

    def __init__(self, api_key: str, api_secret: str, base_url: str = BASE_URL):
        self.api_key = api_key
        self.api_secret = api_secret.encode("utf-8")
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceFuturesClient initialised. Base URL: %s", self.base_url)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sign(self, params: Dict[str, Any]) -> str:
        """Return HMAC-SHA256 signature for the given parameter dict."""
        query_string = urlencode(params)
        signature = hmac.new(self.api_secret, query_string.encode("utf-8"), hashlib.sha256).hexdigest()
        return signature

    def _timestamp(self) -> int:
        """Return current UTC timestamp in milliseconds."""
        return int(time.time() * 1000)

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Dict[str, Any]:
        """
        Execute an HTTP request against the Binance Futures API.

        Args:
            method:   HTTP method ("GET", "POST", etc.)
            endpoint: API path (e.g. "/fapi/v1/order")
            params:   Query / body parameters.
            signed:   Whether to add timestamp + HMAC signature.

        Returns:
            Parsed JSON response as a dict.

        Raises:
            BinanceAPIError: If the exchange returns an error payload.
            NetworkError:    If a network-level exception occurs.
        """
        if params is None:
            params = {}

        if signed:
            params["timestamp"] = self._timestamp()
            params["signature"] = self._sign(params)

        url = f"{self.base_url}{endpoint}"

        logger.debug("➜ %s %s  params=%s", method.upper(), url, {k: v for k, v in params.items() if k != "signature"})

        try:
            if method.upper() == "GET":
                response = self.session.get(url, params=params, timeout=15)
            elif method.upper() == "POST":
                response = self.session.post(url, data=params, timeout=15)
            elif method.upper() == "DELETE":
                response = self.session.delete(url, params=params, timeout=15)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
        except requests.exceptions.Timeout as exc:
            logger.error("Request timed out: %s %s", method, url)
            raise NetworkError(f"Request timed out: {exc}") from exc
        except requests.exceptions.ConnectionError as exc:
            logger.error("Connection error: %s %s – %s", method, url, exc)
            raise NetworkError(f"Connection error: {exc}") from exc
        except requests.exceptions.RequestException as exc:
            logger.error("Unexpected network error: %s", exc)
            raise NetworkError(f"Network error: {exc}") from exc

        logger.debug("◀ HTTP %s  body=%s", response.status_code, response.text[:500])

        try:
            data = response.json()
        except ValueError:
            logger.error("Non-JSON response (HTTP %s): %s", response.status_code, response.text[:200])
            response.raise_for_status()
            raise BinanceAPIError(-1, "Non-JSON response from server")

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            # Binance error payloads: {"code": -XXXX, "msg": "..."}
            code = data.get("code", -1)
            msg = data.get("msg", "Unknown error")
            logger.error("Binance API error: code=%s msg=%s", code, msg)
            raise BinanceAPIError(code, msg)

        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def ping(self) -> bool:
        """Return True if the server is reachable."""
        try:
            self._request("GET", "/fapi/v1/ping")
            logger.info("Server ping successful.")
            return True
        except (NetworkError, BinanceAPIError):
            return False

    def get_server_time(self) -> int:
        """Return server time as a millisecond timestamp."""
        data = self._request("GET", "/fapi/v1/time")
        return data["serverTime"]

    def get_exchange_info(self, symbol: Optional[str] = None) -> Dict[str, Any]:
        """Return exchange information, optionally filtered to one symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol.upper()
        return self._request("GET", "/fapi/v1/exchangeInfo", params=params)

    def get_account(self) -> Dict[str, Any]:
        """Return account information (requires signed request)."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(self, **order_params) -> Dict[str, Any]:
        """
        Submit a new order to the exchange.

        Keyword args should match the Binance Futures POST /fapi/v1/order
        parameters (symbol, side, type, quantity, price, timeInForce, etc.)

        Returns:
            Order response dict from the API.
        """
        logger.info(
            "Placing order: symbol=%s side=%s type=%s qty=%s price=%s",
            order_params.get("symbol"),
            order_params.get("side"),
            order_params.get("type"),
            order_params.get("quantity"),
            order_params.get("price", "N/A"),
        )
        response = self._request("POST", "/fapi/v1/order", params=order_params, signed=True)
        logger.info("Order placed successfully. orderId=%s status=%s", response.get("orderId"), response.get("status"))
        return response

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order."""
        params = {"symbol": symbol.upper(), "orderId": order_id}
        return self._request("DELETE", "/fapi/v1/order", params=params, signed=True)

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        """Return all open orders, optionally filtered by symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol.upper()
        return self._request("GET", "/fapi/v1/openOrders", params=params, signed=True)
