from fastapi import APIRouter, Depends
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from ...models import Signal, Subscription, User
from ...schemas.signal import signal_out
from ...services import monitor
from ..deps import current_user, get_db

router = APIRouter(prefix="/api", tags=["signals"])


@router.get("/signals")
def list_signals(
    unseen: bool = False,
    limit: int = 100,
    user: User = Depends(current_user),
    session: Session = Depends(get_db),
):
    q = select(Signal).where(Signal.user_id == user.id)
    if unseen:
        q = q.where(Signal.seen.is_(False))
    q = q.order_by(Signal.created_at.desc()).limit(min(max(limit, 1), 500))
    return [signal_out(s) for s in session.scalars(q)]


@router.post("/signals/seen")
def mark_seen(ids: list[int], user: User = Depends(current_user), session: Session = Depends(get_db)):
    session.execute(
        update(Signal).where(Signal.user_id == user.id, Signal.id.in_(ids)).values(seen=True)
    )
    session.commit()
    return {"ok": True}


@router.post("/check")
def check_now(user: User = Depends(current_user), session: Session = Depends(get_db)):
    subs = list(session.scalars(select(Subscription).where(Subscription.user_id == user.id)))
    created = monitor.check_subscriptions(session, subs, force=True)
    return [signal_out(s) for s in created]
