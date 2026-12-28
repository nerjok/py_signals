"""Pure SMA crossover logic (no I/O), easy to test."""

from dataclasses import dataclass
from datetime import date

import pandas as pd

BULLISH = "bullish"
BEARISH = "bearish"


@dataclass(frozen=True)
class Analysis:
    ticker: str
    bar_date: date
    price: float
    sma_short: float
    sma_long: float
    state: str  # BULLISH if short SMA > long SMA else BEARISH
    last_cross_date: date | None
    last_cross_direction: str | None


def compute_smas(closes: pd.Series, short: int, long: int) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "close": closes,
            "sma_short": closes.rolling(short).mean(),
            "sma_long": closes.rolling(long).mean(),
        }
    )


def find_crosses(df: pd.DataFrame) -> pd.DataFrame:
    """Rows where the short SMA crossed the long SMA, with a `direction` column."""
    valid = df.dropna(subset=["sma_short", "sma_long"])
    above = valid["sma_short"] > valid["sma_long"]
    changed = above.ne(above.shift())
    changed.iloc[:1] = False  # first valid bar has no previous state
    crosses = valid[changed].copy()
    crosses["direction"] = above[changed].map({True: BULLISH, False: BEARISH})
    return crosses


def analyze(ticker: str, closes: pd.Series, short: int, long: int) -> Analysis | None:
    """Return the current SMA state, or None if there is not enough history."""
    closes = closes.dropna()
    if len(closes) < long:
        return None
    df = compute_smas(closes, short, long)
    last = df.iloc[-1]
    crosses = find_crosses(df)
    last_cross = crosses.iloc[-1] if not crosses.empty else None
    return Analysis(
        ticker=ticker,
        bar_date=pd.Timestamp(df.index[-1]).date(),
        price=float(last["close"]),
        sma_short=float(last["sma_short"]),
        sma_long=float(last["sma_long"]),
        state=BULLISH if last["sma_short"] > last["sma_long"] else BEARISH,
        last_cross_date=pd.Timestamp(crosses.index[-1]).date() if last_cross is not None else None,
        last_cross_direction=str(last_cross["direction"]) if last_cross is not None else None,
    )
