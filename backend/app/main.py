import asyncio
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from app.errors.handlers import register_error_handlers
from app.middlewares.csrf import CsrfMiddleware
from app.middlewares.request_log import RequestLogMiddleware, configure_logging
from app.middlewares.security_headers import SecurityHeadersMiddleware
from app.orm import admin_views  # noqa: F401  (registers the views)
from app.orm.session import SessionLocal
from app.routes import (
    account,
    admin,
    auth,
    close_day,
    companion,
    cron,
    day,
    health,
    me,
    notifications,
    onboarding,
    pages,
    telemetry,
    tools,
    weather,
)
from app.services.privacy.purge import purge_deleted_accounts

PURGE_EVERY_SECONDS = 24 * 60 * 60


async def _purge_daily() -> None:
    """Runs with the API, so the 90-day promise doesn't depend on a second process."""
    while True:
        try:
            async with SessionLocal() as db:
                await purge_deleted_accounts(db)
        except Exception:
            logging.getLogger("zeno.purge").exception("account purge failed")
        await asyncio.sleep(PURGE_EVERY_SECONDS)


@asynccontextmanager
async def _lifespan(_: FastAPI) -> AsyncIterator[None]:
    if os.environ.get("VERCEL"):  # serverless: a cron job calls /cron/purge instead
        yield
        return
    task = asyncio.create_task(_purge_daily())
    yield
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task


def create_app() -> FastAPI:
    app = FastAPI(
        title="Zeno API",
        docs_url="/api/v1/docs",
        openapi_url="/api/v1/openapi.json",
        lifespan=_lifespan,
    )
    configure_logging()
    # Added last runs first: log wraps headers, which wrap the CSRF check.
    app.add_middleware(CsrfMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestLogMiddleware)
    register_error_handlers(app)
    for router in (
        health.router,
        auth.router,
        me.router,
        onboarding.router,
        day.router,
        tools.router,
        companion.router,
        pages.router,
        account.router,
        weather.router,
        close_day.router,
        notifications.router,
        cron.router,
        telemetry.router,
        admin.router,
    ):
        app.include_router(router, prefix="/api/v1")
    return app


app = create_app()
