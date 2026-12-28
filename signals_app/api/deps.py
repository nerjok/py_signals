import re

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..core.db import get_session
from ..models import User

TICKER_RE = re.compile(r"^[A-Z0-9.\-^=]{1,15}$")


def normalize_ticker(raw: str) -> str:
    ticker = raw.strip().upper()
    if not TICKER_RE.match(ticker):
        raise HTTPException(400, "Invalid ticker symbol")
    return ticker


def get_db():
    """Default DB session dependency; create_app() overrides it with its own session factory."""
    yield from get_session()


def current_user(request: Request, session: Session = Depends(get_db)) -> User:
    user_id = request.session.get("user_id")
    user = session.get(User, user_id) if user_id else None
    if user is None:
        raise HTTPException(401, "Not authenticated")
    return user
