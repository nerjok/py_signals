from pydantic import BaseModel, Field

from ..models import Subscription
from ..services import monitor
from .common import clean, iso


class NewSubscription(BaseModel):
    ticker: str = Field(min_length=1, max_length=15)


def subscription_out(sub: Subscription) -> dict:
    a = monitor.analyze_ticker(sub.ticker)
    return {
        "id": sub.id,
        "ticker": sub.ticker,
        "created_at": iso(sub.created_at),
        "last_checked_at": iso(sub.last_checked_at),
        "price": clean(a.price) if a else None,
        "sma_short": clean(a.sma_short) if a else None,
        "sma_long": clean(a.sma_long) if a else None,
        "state": a.state if a else None,
        "bar_date": a.bar_date.isoformat() if a else None,
        "last_cross_date": a.last_cross_date.isoformat() if a and a.last_cross_date else None,
        "last_cross_direction": a.last_cross_direction if a else None,
    }
