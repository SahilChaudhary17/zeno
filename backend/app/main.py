from fastapi import FastAPI

from app.errors.handlers import register_error_handlers
from app.middlewares.csrf import CsrfMiddleware
from app.middlewares.request_log import RequestLogMiddleware, configure_logging
from app.middlewares.security_headers import SecurityHeadersMiddleware
from app.routes import (
    account,
    auth,
    companion,
    day,
    health,
    me,
    onboarding,
    pages,
    tools,
    weather,
)


def create_app() -> FastAPI:
    app = FastAPI(title="Zeno API", docs_url="/api/v1/docs", openapi_url="/api/v1/openapi.json")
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
    ):
        app.include_router(router, prefix="/api/v1")
    return app


app = create_app()
