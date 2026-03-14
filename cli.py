"""
CLI entry point for the Binance Futures Testnet Trading Bot.

Usage examples:
  python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
  python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 80000
  python cli.py place --symbol BTCUSDT --side BUY --type STOP --quantity 0.001 --price 77000 --stop-price 76500
  python cli.py account
  python cli.py ping
"""

import argparse
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceFuturesClient, BinanceAPIError, NetworkError
from bot.logging_config import setup_logging
from bot.orders import OrderPlacer

# ---------------------------------------------------------------------------
# Initialise logging first so all subsequent code benefits from it
# ---------------------------------------------------------------------------
logger = setup_logging(log_dir="logs")


def _get_client() -> BinanceFuturesClient:
    """Load API credentials from environment and return a configured client."""
    load_dotenv()
    api_key = os.getenv("BINANCE_API_KEY", "").strip()
    api_secret = os.getenv("BINANCE_API_SECRET", "").strip()

    if not api_key or not api_secret:
        print(
            "\n[ERROR] BINANCE_API_KEY and BINANCE_API_SECRET must be set "
            "in your environment or in a .env file.\n"
        )
        logger.error("Missing API credentials. Set BINANCE_API_KEY and BINANCE_API_SECRET.")
        sys.exit(1)

    return BinanceFuturesClient(api_key=api_key, api_secret=api_secret)


# ---------------------------------------------------------------------------
# Sub-command handlers
# ---------------------------------------------------------------------------

def cmd_place(args: argparse.Namespace) -> None:
    """Handle the 'place' sub-command."""
    client = _get_client()
    placer = OrderPlacer(client)

    order_type = args.type.upper()

    # Validate and build order
    try:
        if order_type == "MARKET":
            params = {
                "symbol": args.symbol,
                "side": args.side,
                "type": "MARKET",
                "quantity": args.quantity,
            }
            print(placer.format_request_summary(params))
            response = placer.place_market_order(
                symbol=args.symbol,
                side=args.side,
                quantity=args.quantity,
            )

        elif order_type == "LIMIT":
            if not args.price:
                print("[ERROR] --price is required for LIMIT orders.")
                logger.error("--price missing for LIMIT order.")
                sys.exit(1)
            params = {
                "symbol": args.symbol,
                "side": args.side,
                "type": "LIMIT",
                "quantity": args.quantity,
                "price": args.price,
                "timeInForce": args.time_in_force,
            }
            print(placer.format_request_summary(params))
            response = placer.place_limit_order(
                symbol=args.symbol,
                side=args.side,
                quantity=args.quantity,
                price=args.price,
                time_in_force=args.time_in_force,
            )

        elif order_type == "STOP":
            if not args.price:
                print("[ERROR] --price is required for STOP (stop-limit) orders.")
                sys.exit(1)
            if not args.stop_price:
                print("[ERROR] --stop-price is required for STOP orders.")
                sys.exit(1)
            params = {
                "symbol": args.symbol,
                "side": args.side,
                "type": "STOP",
                "quantity": args.quantity,
                "price": args.price,
                "stopPrice": args.stop_price,
                "timeInForce": args.time_in_force,
            }
            print(placer.format_request_summary(params))
            response = placer.place_stop_limit_order(
                symbol=args.symbol,
                side=args.side,
                quantity=args.quantity,
                price=args.price,
                stop_price=args.stop_price,
                time_in_force=args.time_in_force,
            )

        else:
            print(f"[ERROR] Unsupported order type: {order_type}")
            sys.exit(1)

    except ValueError as exc:
        print(f"\n[VALIDATION ERROR] {exc}\n")
        logger.error("Validation error: %s", exc)
        sys.exit(1)
    except BinanceAPIError as exc:
        print(f"\n[API ERROR] {exc}\n")
        sys.exit(1)
    except NetworkError as exc:
        print(f"\n[NETWORK ERROR] {exc}\n")
        sys.exit(1)

    print(placer.format_response_summary(response))
    print("\n✅  Order placed successfully!\n")


def cmd_account(args: argparse.Namespace) -> None:
    """Handle the 'account' sub-command – display account balances."""
    client = _get_client()
    try:
        account = client.get_account()
    except (BinanceAPIError, NetworkError) as exc:
        print(f"\n[ERROR] {exc}\n")
        sys.exit(1)

    assets = [a for a in account.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
    print("\n" + "=" * 50)
    print("  ACCOUNT BALANCES (non-zero assets)")
    print("=" * 50)
    for asset in assets:
        print(
            f"  {asset['asset']:<10} wallet={asset['walletBalance']:>15}  "
            f"unrealised PnL={asset.get('unrealizedProfit', 'N/A')}"
        )
    print("=" * 50 + "\n")


def cmd_ping(args: argparse.Namespace) -> None:
    """Handle the 'ping' sub-command – check server connectivity."""
    client = _get_client()
    ok = client.ping()
    if ok:
        print("✅  Server is reachable.")
    else:
        print("❌  Server is NOT reachable.")
        sys.exit(1)


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Market buy
  python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Limit sell
  python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 85000

  # Stop-limit buy  (bonus order type)
  python cli.py place --symbol BTCUSDT --side BUY --type STOP --quantity 0.001 --price 77000 --stop-price 76500

  # View account balances
  python cli.py account

  # Ping the testnet server
  python cli.py ping
        """,
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # --- place ---
    place_parser = subparsers.add_parser("place", help="Place a new order")
    place_parser.add_argument(
        "--symbol", required=True, metavar="SYMBOL",
        help="Trading pair symbol, e.g. BTCUSDT"
    )
    place_parser.add_argument(
        "--side", required=True, choices=["BUY", "SELL"],
        help="Order side: BUY or SELL"
    )
    place_parser.add_argument(
        "--type", required=True, choices=["MARKET", "LIMIT", "STOP"], dest="type",
        help="Order type: MARKET, LIMIT, or STOP (stop-limit)"
    )
    place_parser.add_argument(
        "--quantity", required=True, metavar="QTY",
        help="Order quantity (base asset units)"
    )
    place_parser.add_argument(
        "--price", default=None, metavar="PRICE",
        help="Limit/stop-limit order price (required for LIMIT and STOP)"
    )
    place_parser.add_argument(
        "--stop-price", default=None, dest="stop_price", metavar="STOP_PRICE",
        help="Trigger price for STOP orders"
    )
    place_parser.add_argument(
        "--time-in-force", default="GTC", dest="time_in_force",
        choices=["GTC", "IOC", "FOK"],
        help="Time in force for LIMIT/STOP orders (default: GTC)"
    )
    place_parser.set_defaults(func=cmd_place)

    # --- account ---
    account_parser = subparsers.add_parser("account", help="Show account balances")
    account_parser.set_defaults(func=cmd_account)

    # --- ping ---
    ping_parser = subparsers.add_parser("ping", help="Ping the testnet server")
    ping_parser.set_defaults(func=cmd_ping)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if hasattr(args, "func"):
        args.func(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
