# 🤖 Binance Futures Testnet Trading Bot

A Python CLI application for placing **Market**, **Limit**, and **Stop-Limit** orders on [Binance Futures Testnet](https://testnet.binancefuture.com) (USDT-M). Features structured logging, exchange-filter validation, and a rich terminal UI.

---

## ✨ Features

- **Three order types**: Market, Limit, and Stop-Limit (bonus)
- **Both sides**: BUY and SELL
- **Smart validation**: Fetches exchange filters (LOT_SIZE, PRICE_FILTER) and adjusts quantity/price to valid step sizes before submission
- **Rich CLI output**: Colored tables, confirmation prompts, status indicators
- **Structured logging**: Dual output — concise console + detailed rotating log file
- **Robust error handling**: Validation errors, API rejections, and network failures all handled gracefully

## 📁 Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py
│   ├── models.py
│   ├── orders.py
│   ├── validators.py
│   └── logging_config.py
├── cli.py
├── .env.example
├── .gitignore
├── requirements.txt
├── README.md
└── logs/
```

## 🚀 Setup

### Prerequisites

- **Python 3.9+**
- A [Binance Futures Testnet](https://testnet.binancefuture.com) account with API credentials

### Installation

```bash
cd trading_bot

python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt

cp .env.example .env
```

Edit `.env` and paste your Binance Futures Testnet API key and secret.

### Getting Testnet API Keys

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Click **API Key** in the bottom left
4. Generate a new key pair
5. Make sure **Enable Spot & Margin & Stock Trading** is checked under API restrictions
6. Copy both the API Key and Secret into your `.env` file

## 📖 Usage

All commands follow this pattern:

```bash
python cli.py order <type> --symbol <PAIR> --side <BUY|SELL> --quantity <QTY> [options]
```

### Market Order

Executes immediately at the current market price.

```bash
python cli.py order market --symbol BTCUSDT --side BUY --quantity 0.001

python cli.py order market -s ETHUSDT --side SELL -q 0.01 -y
```

### Limit Order

Placed at a specific price; fills when the market reaches that price.

```bash
python cli.py order limit --symbol BTCUSDT --side BUY --quantity 0.001 --price 95000

python cli.py order limit -s ETHUSDT --side SELL -q 0.05 -p 4000
```

### Stop-Limit Order (Bonus)

Triggers a market order when the stop price is hit.

```bash
python cli.py order stop-limit --symbol BTCUSDT --side SELL --quantity 0.001 --stop-price 90000

python cli.py order stop-limit -s BTCUSDT --side SELL -q 0.001 --stop-price 90000 -p 89500
```

### Options

| Flag | Short | Description |
|------|-------|-------------|
| `--verbose` | `-v` | Enable debug-level console output |
| `--yes` | `-y` | Skip the confirmation prompt |
| `--help` | | Show command help |

### Getting Help

```bash
python cli.py --help
python cli.py order --help
python cli.py order market --help
```

## 📋 Example Output

```
┌──────────────────────────────┐
│   📋 Order Request Summary   │
├──────────────────────────────┤
│  Symbol       BTCUSDT        │
│  Side         BUY            │
│  Type         MARKET         │
│  Quantity     0.001          │
└──────────────────────────────┘

🔔 Proceed with this order? [Y/n]: y

┌──────────────────────────────┐
│     ✅ Order Response        │
├──────────────────────────────┤
│  Order ID     123456789      │
│  Symbol       BTCUSDT        │
│  Side         BUY            │
│  Type         MARKET         │
│  Status       FILLED         │
│  Quantity     0.001 / 0.001  │
│  Avg Price    97234.50       │
└──────────────────────────────┘

✅ Order placed successfully! (ID: 123456789)
```

## 📝 Logging

Log files are written to the `logs/` directory:

- **File**: `logs/trading_bot_YYYY-MM-DD.log` — DEBUG level, rotating (5 MB max, 5 backups)
- **Console**: INFO level (or DEBUG with `--verbose`)

Log entries include timestamps, log levels, and structured messages for:
- API connection events
- Order request parameters
- Full API responses
- Validation adjustments
- Errors with context

Sample log files are included in `logs/` for reference:
- `sample_market_order.log` — MARKET BUY order lifecycle
- `sample_limit_order.log` — LIMIT SELL order lifecycle

## 🏗️ Architecture

```
CLI Layer (cli.py)
    │
    ├─ Typer commands parse user input
    ├─ Rich tables display summaries
    └─ Calls ↓
        │
Order Layer (bot/orders.py)
    │
    ├─ Fetches exchange info
    ├─ Validates via validators.py
    └─ Places via ↓
        │
Client Layer (bot/client.py)
    │
    ├─ Direct REST calls with HMAC-SHA256 signing
    ├─ Testnet configuration
    └─ Exception translation
```

**Key design decisions**:
- **Separation of concerns**: CLI rendering is fully separate from API logic
- **Exchange-aware validation**: Quantities and prices are checked against real exchange filters before submission
- **Typed data models**: `OrderRequest` and `OrderResponse` dataclasses enforce structure
- **Exception hierarchy**: `ValidationError` → `OrderExecutionError` → `BinanceClientError` for granular handling

## ⚠️ Assumptions & Limitations

1. **Testnet only** — All API calls target `https://testnet.binancefuture.com`. Never use real credentials.
2. **USDT-M Futures** — This bot uses USDT-margined futures endpoints. Coin-margined futures are not supported.
3. **No position management** — The bot places individual orders but does not track open positions or implement strategies.
4. **No websocket streaming** — Price data is not streamed in real-time. Orders use REST API only.
5. **Testnet liquidity** — Testnet may have limited liquidity; market orders may partially fill or slip.
6. **Stop-Limit uses STOP_MARKET** — The bonus stop-limit feature uses Binance's `STOP_MARKET` type, which triggers a market order at the stop price.
7. **API Key Permissions** — The API key must have trading permissions enabled (Enable Spot & Margin & Stock Trading) in addition to reading.

## 📄 License

This project is for educational and assessment purposes.
