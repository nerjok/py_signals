from fastapi import APIRouter, Depends, HTTPException

from ...core.config import settings
from ...models import User
from ...schemas.common import clean
from ...services import market
from ...services.sma import compute_smas, find_crosses
from ..deps import current_user, normalize_ticker

router = APIRouter(prefix="/api", tags=["chart"])


@router.get("/chart/{ticker}")
def chart(ticker: str, user: User = Depends(current_user)):
    ticker = normalize_ticker(ticker)
    closes = market.get_closes(ticker)
    if closes.empty:
        raise HTTPException(404, f"No data for {ticker}")
    df = compute_smas(closes, settings.short_window, settings.long_window)
    crosses = find_crosses(df)
    return {
        "ticker": ticker,
        "dates": [d.date().isoformat() for d in df.index],
        "close": [clean(v) for v in df["close"]],
        "sma_short": [clean(v) for v in df["sma_short"]],
        "sma_long": [clean(v) for v in df["sma_long"]],
        "crosses": [
            {"date": d.date().isoformat(), "direction": row["direction"], "price": clean(row["close"])}
            for d, row in crosses.iterrows()
        ],
    }
