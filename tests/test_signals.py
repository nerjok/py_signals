import numpy as np
import pandas as pd

from signals_app.services.sma import BEARISH, BULLISH, analyze, compute_smas, find_crosses


def series(values):
    return pd.Series(values, index=pd.bdate_range("2024-01-01", periods=len(values)), dtype=float)


def test_not_enough_history_returns_none():
    assert analyze("X", series(range(59)), 20, 60) is None


def test_rising_prices_are_bullish_without_cross():
    a = analyze("X", series(np.linspace(10, 50, 120)), 20, 60)
    assert a.state == BULLISH
    assert a.last_cross_date is None


def test_detects_bearish_then_bullish_cross():
    up, down, up2 = np.linspace(10, 50, 100), np.linspace(50, 20, 60), np.linspace(20, 80, 80)
    closes = series(np.concatenate([up, down, up2]))
    crosses = find_crosses(compute_smas(closes, 20, 60))
    assert list(crosses["direction"]) == [BEARISH, BULLISH]
    # Bearish cross must happen after the downtrend starts.
    assert crosses.index[0] > closes.index[100]

    a = analyze("X", closes, 20, 60)
    assert a.state == BULLISH
    assert a.last_cross_direction == BULLISH
    assert a.last_cross_date == crosses.index[-1].date()
