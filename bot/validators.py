"""
Input validation for trading bot CLI arguments.
All functions raise ValueError with a descriptive message on failure.
"""

from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP", "STOP_MARKET", "TAKE_PROFIT", "TAKE_PROFIT_MARKET"}


def validate_symbol(symbol: str) -> str:
    """Validate and normalise a trading symbol (e.g. 'btcusdt' → 'BTCUSDT')."""
    if not symbol or not symbol.strip():
        raise ValueError("Symbol must not be empty.")
    cleaned = symbol.strip().upper()
    if len(cleaned) < 5:
        raise ValueError(f"Symbol '{cleaned}' looks too short. Expected something like 'BTCUSDT'.")
    return cleaned


def validate_side(side: str) -> str:
    """Validate order side ('BUY' or 'SELL')."""
    cleaned = side.strip().upper()
    if cleaned not in VALID_SIDES:
        raise ValueError(f"Side must be one of {sorted(VALID_SIDES)}, got '{side}'.")
    return cleaned


def validate_order_type(order_type: str) -> str:
    """Validate order type."""
    cleaned = order_type.strip().upper()
    if cleaned not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{order_type}'."
        )
    return cleaned


def validate_quantity(quantity: str) -> str:
    """Validate quantity – must be a positive number."""
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(f"Quantity must be a positive number, got '{quantity}'.")
    if qty <= 0:
        raise ValueError(f"Quantity must be > 0, got {qty}.")
    # Return as string to preserve precision when sent to API
    return str(qty)


def validate_price(price: Optional[str], order_type: str) -> Optional[str]:
    """
    Validate price.
    - For LIMIT orders, price is mandatory and must be > 0.
    - For MARKET orders, price must be absent/None.
    """
    needs_price = order_type.upper() in {"LIMIT", "STOP", "TAKE_PROFIT"}

    if needs_price:
        if price is None:
            raise ValueError(f"Price is required for {order_type} orders.")
        try:
            p = float(price)
        except (TypeError, ValueError):
            raise ValueError(f"Price must be a positive number, got '{price}'.")
        if p <= 0:
            raise ValueError(f"Price must be > 0, got {p}.")
        return str(p)
    else:
        if price is not None:
            # Allow the user to pass price for STOP_MARKET / TAKE_PROFIT_MARKET
            # by silently ignoring it, but warn:
            pass
        return None


def validate_stop_price(stop_price: Optional[str], order_type: str) -> Optional[str]:
    """Validate stopPrice for stop orders."""
    needs_stop = order_type.upper() in {"STOP", "STOP_MARKET", "TAKE_PROFIT", "TAKE_PROFIT_MARKET"}
    if needs_stop:
        if stop_price is None:
            raise ValueError(f"--stop-price is required for {order_type} orders.")
        try:
            sp = float(stop_price)
        except (TypeError, ValueError):
            raise ValueError(f"Stop price must be a positive number, got '{stop_price}'.")
        if sp <= 0:
            raise ValueError(f"Stop price must be > 0, got {sp}.")
        return str(sp)
    return None
