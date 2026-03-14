#!/usr/bin/env python3
"""
Quick-test script: places one MARKET and one LIMIT order on the testnet.
Run this after setting up your .env file to generate the required log files.

Usage:
    python3 run_tests.py
"""

import os
import sys
from dotenv import load_dotenv

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(__file__))

from bot.logging_config import setup_logging
from bot.client import BinanceFuturesClient, BinanceAPIError, NetworkError
from bot.orders import OrderPlacer

logger = setup_logging(log_dir="logs")


def main():
    load_dotenv()
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        print("[ERROR] Set BINANCE_API_KEY and BINANCE_API_SECRET in your .env file first.")
        sys.exit(1)

    client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)
    placer = OrderPlacer(client)

    # ---------------------------------------------------------------
    # 1) MARKET order
    # ---------------------------------------------------------------
    print("\n" + "=" * 60)
    print("TEST 1: MARKET BUY 0.002 BTCUSDT")
    print("=" * 60)
    try:
        response = placer.place_market_order(symbol="BTCUSDT", side="BUY", quantity="0.002")
        print(placer.format_response_summary(response))
        print("\n✅  MARKET order placed successfully!\n")
    except (BinanceAPIError, NetworkError, ValueError) as exc:
        print(f"\n❌  MARKET order failed: {exc}\n")

    # ---------------------------------------------------------------
    # 2) LIMIT order (price well below market so it stays open)
    # ---------------------------------------------------------------
    print("=" * 60)
    print("TEST 2: LIMIT BUY 0.002 BTCUSDT @ $60,000")
    print("=" * 60)
    try:
        response = placer.place_limit_order(
            symbol="BTCUSDT", side="BUY", quantity="0.002", price="60000"
        )
        print(placer.format_response_summary(response))
        print("\n✅  LIMIT order placed successfully!\n")
    except (BinanceAPIError, NetworkError, ValueError) as exc:
        print(f"\n❌  LIMIT order failed: {exc}\n")

    print(f"Log file written to logs/ directory.")


if __name__ == "__main__":
    main()
