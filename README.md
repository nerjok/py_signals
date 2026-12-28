# Stock Signals

Web app that follows stocks you subscribe to and alerts you when the **20-day SMA
crosses the 60-day SMA** (bullish = short crosses above long, bearish = below).

- Multi-user: register / log in, each user has their own list of subscriptions
- Background monitor checks all subscribed tickers periodically (yfinance daily bars)
- New crossovers pop up as a dialog in the browser and are kept in a signal history
- Chart of close price, SMA 20, SMA 60 and past crossover points per ticker

## Run locally

With [uv](https://docs.astral.sh/uv/) (creates the venv and installs deps automatically):

```powershell
uv run fastapi dev
```

Or with plain pip:

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -e ".[dev]"
.\.venv\Scripts\fastapi dev
```

Open http://127.0.0.1:8000 (API docs at `/docs`), register, and subscribe to tickers
(e.g. `AAPL`, `MSFT`, `BTC-USD`). The app entrypoint is configured in `pyproject.toml`
under `[tool.fastapi]`; use `fastapi run` for production (no auto-reload).

Run tests: `uv run --extra dev pytest`

Behind a corporate proxy, set `HTTPS_PROXY` / `HTTP_PROXY` (e.g. `http://wss.sebank.se:80`)
for both `pip` and the running app — yfinance needs it to download prices.

## How signals work

When you subscribe, the current trend (SMA short above/below SMA long) is recorded.
Each monitor run (default every 15 min, or via **Check now**) recomputes it; if the
trend flipped, a signal is stored for every user following that ticker and shown as a
popup (the UI polls every 30 s). Historic crossovers before subscribing don't alert.

Note: during market hours yfinance's last daily bar reflects the live price, so a
crossover can appear intraday and reverse before the close.

## Configuration (environment variables)

| Variable | Default | Description |
|---|---|---|
| `SECRET_KEY` | random per start | Session signing key — **set in production** |
| `DATABASE_URL` | `sqlite:///./signals.db` | Any SQLAlchemy URL |
| `SMA_SHORT` / `SMA_LONG` | `20` / `60` | Moving-average windows (days) |
| `CHECK_INTERVAL_SECONDS` | `900` | Monitor interval |
| `MARKET_CACHE_SECONDS` | `300` | Cache for price data used by the UI |
| `HISTORY_PERIOD` | `1y` | History downloaded from yfinance |
| `ENABLE_MONITOR` | `1` | Set `0` to disable background checks |
| `HTTPS_ONLY_COOKIES` | `0` | Set `1` when served over HTTPS |

## Deploy

```bash
echo "SECRET_KEY=$(python -c 'import secrets;print(secrets.token_hex(32))')" > .env
docker compose up -d --build
```

Run a **single** app process/worker (the monitor runs inside it). Put it behind a
reverse proxy with HTTPS and set `HTTPS_ONLY_COOKIES=1`.

## Layout

```
signals_app/
  main.py        App factory: middleware, DB override, router registration
  api/
    deps.py      Shared dependencies (DB session, current user, ticker validation)
    routers/     auth, subscriptions, signals, chart, system
  core/          config.py, security.py, db.py
  models/        user.py, subscription.py, signal.py (re-exported from __init__)
  schemas/       Pydantic request models + JSON serializers
  services/      monitor.py (periodic crossover check), market.py (yfinance + cache),
                 sma.py (pure SMA / crossover logic)
  static/        browser UI (HTML/CSS/JS + Chart.js)
tests/
```


 .\.venv\Scripts\python -m signals_app