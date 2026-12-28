import math
from datetime import datetime, timezone


def clean(value) -> float | None:
    if value is None:
        return None
    value = float(value)
    return None if math.isnan(value) else round(value, 4)


def iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    # SQLite drops tzinfo; stored values are UTC.
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).isoformat()
