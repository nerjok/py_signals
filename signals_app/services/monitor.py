"""Periodic check of all subscriptions; creates Signal rows when SMAs cross."""

import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import settings
from ..models import Signal, Subscription, utcnow
from . import market
from .sma import Analysis, analyze

log = logging.getLogger(__name__)


def analyze_ticker(ticker: str, *, force: bool = False) -> Analysis | None:
    closes = market.get_closes(ticker, force=force)
    return analyze(ticker, closes, settings.short_window, settings.long_window)


def check_subscriptions(session: Session, subs: list[Subscription], *, force: bool = True) -> list[Signal]:
    """Evaluate subscriptions; emit a Signal when the SMA state flips since the last check.

    The first evaluation only records the state, so subscribing doesn't fire an alert
    for a crossover that happened in the past.
    """
    created: list[Signal] = []
    analyses: dict[str, Analysis | None] = {}
    for sub in subs:
        if sub.ticker not in analyses:
            analyses[sub.ticker] = analyze_ticker(sub.ticker, force=force)
        a = analyses[sub.ticker]
        if a is None:
            continue
        if sub.last_state is not None and sub.last_state != a.state:
            signal = Signal(
                user_id=sub.user_id,
                ticker=sub.ticker,
                direction=a.state,
                price=a.price,
                sma_short=a.sma_short,
                sma_long=a.sma_long,
                bar_date=a.bar_date,
            )
            session.add(signal)
            created.append(signal)
            log.info("Signal %s %s for user %s", sub.ticker, a.state, sub.user_id)
        sub.last_state = a.state
        sub.last_checked_at = utcnow()
    session.commit()
    return created


def check_all(session_factory) -> int:
    with session_factory() as session:
        subs = list(session.scalars(select(Subscription)))
        return len(check_subscriptions(session, subs))


async def run_forever(session_factory) -> None:
    while True:
        try:
            n = await asyncio.to_thread(check_all, session_factory)
            log.info("Monitor run finished, %d new signal(s)", n)
        except Exception:
            log.exception("Monitor run failed")
        await asyncio.sleep(settings.check_interval_seconds)
