from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ...core.config import settings
from ...models import Subscription, User
from ...schemas.subscription import NewSubscription, subscription_out
from ...services import monitor
from ..deps import current_user, get_db, normalize_ticker

router = APIRouter(prefix="/api/subscriptions", tags=["subscriptions"])


@router.get("")
def list_subscriptions(user: User = Depends(current_user), session: Session = Depends(get_db)):
    subs = session.scalars(
        select(Subscription).where(Subscription.user_id == user.id).order_by(Subscription.ticker)
    )
    return [subscription_out(s) for s in subs]


@router.post("", status_code=201)
def add_subscription(
    body: NewSubscription, user: User = Depends(current_user), session: Session = Depends(get_db)
):
    ticker = normalize_ticker(body.ticker)
    if monitor.analyze_ticker(ticker) is None:
        raise HTTPException(
            400, f"No data for '{ticker}' or fewer than {settings.long_window} daily bars available"
        )
    sub = Subscription(user_id=user.id, ticker=ticker)
    session.add(sub)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, f"Already subscribed to {ticker}")
    # Record the initial state so only future crossovers trigger alerts.
    monitor.check_subscriptions(session, [sub], force=False)
    return subscription_out(sub)


@router.delete("/{sub_id}", status_code=204)
def delete_subscription(sub_id: int, user: User = Depends(current_user), session: Session = Depends(get_db)):
    sub = session.get(Subscription, sub_id)
    if sub is None or sub.user_id != user.id:
        raise HTTPException(404, "Subscription not found")
    session.delete(sub)
    session.commit()
