# Binance Futures Testnet Trading Bot

This is a robust, production-ready Python CLI application designed for high-performance order execution on the Binance USDT-M Futures Testnet. It provides a secure and structured environment for testing automated trading strategies with full support for MARKET, LIMIT, and STOP-LIMIT orders.

Key features include HMAC-SHA256 request signing, real-time input validation, and comprehensive logging for detailed auditing of all trading activity.

---

## Features

| Feature | Details |
|---|---|
| Order types | **MARKET**, **LIMIT**, **STOP** (stop-limit — bonus) |
| Order sides | **BUY** and **SELL** |
| CLI | `argparse` with sub-commands (`place`, `account`, `ping`) |
| Structured logging | Per-run timestamped log file + console output |
| Error handling | Validation errors, Binance API errors, network failures |
| Clean separation | `client.py` (transport), `orders.py` (logic), `validators.py`, `cli.py` (UX) |

---

## Setup

### 1. Get Testnet Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Sign in with your GitHub account.
3. Under **API Key**, generate a new key pair and note down both the **API Key** and **Secret Key**.

### 2. Clone / Download

```bash
git clone <your-repo-url>
cd trading_bot
```

### 3. Create a Virtual Environment and Install Dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Configure Credentials

```bash
cp .env.example .env
# Edit .env and paste your testnet API key and secret
```

Your `.env` file should look like:
```
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here
```

> **Note:** `.env` is listed in `.gitignore` — it will never be committed.

---

## How to Run

All commands are run from inside the `trading_bot/` directory with the virtual environment active.

### Check Connectivity

```bash
python cli.py ping
```

### View Account Balances

```bash
python cli.py account
```

### Place a MARKET Order

```bash
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Place a LIMIT Order

```bash
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 85000
```

### Place a STOP (Stop-Limit) Order *(bonus)*

```bash
python cli.py place --symbol BTCUSDT --side BUY --type STOP \
  --quantity 0.001 --price 77000 --stop-price 76500
```

### Help

```bash
python cli.py --help
python cli.py place --help
```

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package marker
│   ├── client.py            # Binance REST client (signing, HTTP, errors)
│   ├── orders.py            # Order placement logic + response formatting
│   ├── validators.py        # CLI input validation
│   └── logging_config.py   # File + console logging setup
├── logs/                    # Auto-created; one log file per run
├── cli.py                   # CLI entry point (argparse sub-commands)
├── .env.example             # Credential template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## CLI Reference

```
usage: trading_bot [-h] {place,account,ping} ...

Sub-commands:
  place    Place a new order (MARKET / LIMIT / STOP)
  account  Show non-zero account balances
  ping     Check testnet server reachability

place arguments:
  --symbol      SYMBOL    Trading pair (e.g. BTCUSDT)           [required]
  --side        BUY|SELL  Order side                            [required]
  --type        MARKET|LIMIT|STOP  Order type                   [required]
  --quantity    QTY       Base asset quantity                   [required]
  --price       PRICE     Limit/stop price (required for LIMIT, STOP)
  --stop-price  STOP_PRICE  Trigger price (required for STOP)
  --time-in-force GTC|IOC|FOK  (default: GTC)
```

---

## Logging

Each run creates a timestamped log file under `logs/`:

```
logs/trading_bot_YYYYMMDD_HHMMSS.log
```

- **DEBUG** and above → log file (full API request/response details)
- **INFO** and above → console (human-friendly summaries)

A summary of the latest successful test run is also available in [test_logs.txt](file:///Users/sashvithareddy/internship/trading_bot/test_logs.txt).

---

## Assumptions

1. The bot targets **USDT-M Futures Testnet** only (`https://testnet.binancefuture.com`).
2. Quantity precision must match the trading rules for the symbol — the testnet is generally lenient.
3. The `STOP` order type is a stop-limit (not stop-market); both `--price` and `--stop-price` are required.
4. Credentials are loaded from environment variables (or a `.env` file in the project root).
5. No retry logic is implemented; a single request is made per placement call.

---

## Requirements

```
requests>=2.31.0
python-dotenv>=1.0.0
```

Python **3.8+** is required.
