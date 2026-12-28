import asyncio
import contextlib
import logging

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from .api.deps import get_db
from .api.routers import auth, chart, signals, subscriptions, system
from .core import db
from .core.config import settings
from .services import monitor

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def create_app(session_factory=None, enable_monitor: bool | None = None) -> FastAPI:
    session_factory = session_factory or db.SessionLocal
    enable_monitor = settings.enable_monitor if enable_monitor is None else enable_monitor

    @contextlib.asynccontextmanager
    async def lifespan(app: FastAPI):
        db.init_db(session_factory.kw["bind"])
        task = asyncio.create_task(monitor.run_forever(session_factory)) if enable_monitor else None
        yield
        if task:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task

    app = FastAPI(title="Stock Signals", lifespan=lifespan)
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.secret_key,
        same_site="lax",
        https_only=settings.https_only_cookies,
        max_age=14 * 24 * 3600,
    )

    def _get_db():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = _get_db

    for module in (auth, subscriptions, chart, signals, system):
        app.include_router(module.router)
    app.mount("/static", StaticFiles(directory=system.STATIC_DIR), name="static")
    return app


app = create_app()
