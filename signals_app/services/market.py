"""Market data access (yfinance) with a small in-memory cache."""

import logging
import threading
import time

import pandas as pd

from ..core.config import settings

log = logging.getLogger(__name__)

_cache: dict[str, tuple[float, pd.Series]] = {}
_lock = threading.Lock()


def _download(ticker: str, period: str) -> pd.Series:
    import yfinance as yf

    hist = yf.Ticker(ticker).history(period=period, interval="1d", auto_adjust=True)
    if hist is None or hist.empty or "Close" not in hist:
        return pd.Series(dtype=float)
    closes = hist["Close"].dropna()
    closes.index = pd.DatetimeIndex(closes.index).tz_localize(None)
    return closes


def get_closes(ticker: str, *, force: bool = False) -> pd.Series:
    """Daily closing prices for `ticker`. Empty series if unknown / unavailable."""
    ticker = ticker.upper()
    now = time.monotonic()
    with _lock:
        cached = _cache.get(ticker)
    if cached and not force and now - cached[0] < settings.market_cache_seconds:
        return cached[1]
    try:
        closes = _download(ticker, settings.history_period)
    except Exception:  # network / parsing errors from yfinance
        log.exception("Failed to download %s", ticker)
        return cached[1] if cached else pd.Series(dtype=float)
    with _lock:
        _cache[ticker] = (now, closes)
    return closes


def clear_cache() -> None:
    with _lock:
        _cache.clear()
