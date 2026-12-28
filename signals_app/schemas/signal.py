from ..models import Signal
from .common import clean, iso


def signal_out(s: Signal) -> dict:
    return {
        "id": s.id,
        "ticker": s.ticker,
        "direction": s.direction,
        "price": clean(s.price),
        "sma_short": clean(s.sma_short),
        "sma_long": clean(s.sma_long),
        "bar_date": s.bar_date.isoformat(),
        "created_at": iso(s.created_at),
        "seen": s.seen,
    }
