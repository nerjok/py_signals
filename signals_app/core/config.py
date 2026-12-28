import os
import secrets
from dataclasses import dataclass, field


def _int(name: str, default: int) -> int:
    return int(os.getenv(name, default))


@dataclass(frozen=True)
class Settings:
    database_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", "sqlite:///./signals.db"))
    # Set SECRET_KEY in production, otherwise sessions are invalidated on every restart.
    secret_key: str = field(default_factory=lambda: os.getenv("SECRET_KEY") or secrets.token_hex(32))
    short_window: int = field(default_factory=lambda: _int("SMA_SHORT", 20))
    long_window: int = field(default_factory=lambda: _int("SMA_LONG", 60))
    check_interval_seconds: int = field(default_factory=lambda: _int("CHECK_INTERVAL_SECONDS", 900))
    market_cache_seconds: int = field(default_factory=lambda: _int("MARKET_CACHE_SECONDS", 300))
    history_period: str = field(default_factory=lambda: os.getenv("HISTORY_PERIOD", "1y"))
    enable_monitor: bool = field(default_factory=lambda: os.getenv("ENABLE_MONITOR", "1") == "1")
    https_only_cookies: bool = field(default_factory=lambda: os.getenv("HTTPS_ONLY_COOKIES", "0") == "1")


settings = Settings()
