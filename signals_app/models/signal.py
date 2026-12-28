from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from ..core.db import Base
from .base import utcnow


class Signal(Base):
    """A crossover event delivered to a user."""

    __tablename__ = "signals"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    ticker: Mapped[str] = mapped_column(String(16))
    direction: Mapped[str] = mapped_column(String(8))  # bullish | bearish
    price: Mapped[float] = mapped_column(Float)
    sma_short: Mapped[float] = mapped_column(Float)
    sma_long: Mapped[float] = mapped_column(Float)
    bar_date: Mapped[date] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    seen: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
