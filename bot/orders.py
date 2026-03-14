"""
Order placement logic for the trading bot.
Builds order parameter dicts and delegates to the BinanceFuturesClient.
"""

import logging
from typing import Any, Dict, Optional

from bot.client import BinanceFuturesClient, BinanceAPIError, NetworkError
from bot.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)

logger = logging.getLogger("trading_bot.orders")


class OrderPlacer:
    """
    High-level order placement interface.

    Validates inputs, constructs parameter payloads, submits orders through
    the client, and formats results for display.
    """

    def __init__(self, client: BinanceFuturesClient):
        self.client = client

    # ------------------------------------------------------------------
    # Public methods
    # ------------------------------------------------------------------

    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: str,
    ) -> Dict[str, Any]:
        """Place a MARKET order."""
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        quantity = validate_quantity(quantity)

        params = {
            "symbol": symbol,
            "side": side,
            "type": "MARKET",
            "quantity": quantity,
        }
        return self._submit(params)

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: str,
        price: str,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        """Place a LIMIT order."""
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        quantity = validate_quantity(quantity)
        price = validate_price(price, "LIMIT")

        params = {
            "symbol": symbol,
            "side": side,
            "type": "LIMIT",
            "quantity": quantity,
            "price": price,
            "timeInForce": time_in_force,
        }
        return self._submit(params)

    def place_stop_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: str,
        price: str,
        stop_price: str,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        """Place a STOP (stop-limit) order. Bonus order type."""
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        quantity = validate_quantity(quantity)
        price = validate_price(price, "STOP")
        stop_price = validate_stop_price(stop_price, "STOP")

        params = {
            "symbol": symbol,
            "side": side,
            "type": "STOP",
            "quantity": quantity,
            "price": price,
            "stopPrice": stop_price,
            "timeInForce": time_in_force,
        }
        return self._submit(params)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _submit(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Submit the order and return the response.
        Exceptions from the client layer bubble up unchanged so the CLI
        can format them appropriately.
        """
        order_type = params.get("type", "UNKNOWN")
        logger.info("Submitting %s order: %s", order_type, params)
        try:
            response = self.client.place_order(**params)
        except BinanceAPIError as exc:
            logger.error("API error placing %s order: %s", order_type, exc)
            raise
        except NetworkError as exc:
            logger.error("Network error placing %s order: %s", order_type, exc)
            raise

        logger.debug("Raw order response: %s", response)
        return response

    # ------------------------------------------------------------------
    # Formatting helpers (used by CLI)
    # ------------------------------------------------------------------

    @staticmethod
    def format_request_summary(params: Dict[str, Any]) -> str:
        """Return a human-readable summary of the order request."""
        lines = [
            "=" * 50,
            "  ORDER REQUEST SUMMARY",
            "=" * 50,
            f"  Symbol       : {params.get('symbol', 'N/A')}",
            f"  Side         : {params.get('side', 'N/A')}",
            f"  Type         : {params.get('type', 'N/A')}",
            f"  Quantity     : {params.get('quantity', 'N/A')}",
        ]
        if "price" in params:
            lines.append(f"  Price        : {params['price']}")
        if "stopPrice" in params:
            lines.append(f"  Stop Price   : {params['stopPrice']}")
        if "timeInForce" in params:
            lines.append(f"  TimeInForce  : {params['timeInForce']}")
        lines.append("=" * 50)
        return "\n".join(lines)

    @staticmethod
    def format_response_summary(response: Dict[str, Any]) -> str:
        """Return a human-readable summary of the API order response."""
        lines = [
            "=" * 50,
            "  ORDER RESPONSE DETAILS",
            "=" * 50,
            f"  Order ID     : {response.get('orderId', 'N/A')}",
            f"  Client ID    : {response.get('clientOrderId', 'N/A')}",
            f"  Symbol       : {response.get('symbol', 'N/A')}",
            f"  Side         : {response.get('side', 'N/A')}",
            f"  Type         : {response.get('type', 'N/A')}",
            f"  Status       : {response.get('status', 'N/A')}",
            f"  Orig Qty     : {response.get('origQty', 'N/A')}",
            f"  Executed Qty : {response.get('executedQty', 'N/A')}",
            f"  Avg Price    : {response.get('avgPrice', 'N/A')}",
            f"  Price        : {response.get('price', 'N/A')}",
        ]
        if response.get("stopPrice"):
            lines.append(f"  Stop Price   : {response['stopPrice']}")
        lines.append("=" * 50)
        return "\n".join(lines)
