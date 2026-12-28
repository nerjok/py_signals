from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

from ...core.config import settings

STATIC_DIR = Path(__file__).parents[2] / "static"

router = APIRouter()


@router.get("/api/config", tags=["system"])
def config():
    return {
        "short_window": settings.short_window,
        "long_window": settings.long_window,
        "check_interval_seconds": settings.check_interval_seconds,
    }


@router.get("/healthz", tags=["system"])
def healthz():
    return {"status": "ok"}


@router.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")
