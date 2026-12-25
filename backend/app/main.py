from fastapi import FastAPI

from app.errors.handlers import register_error_handlers
from app.middlewares.csrf import CsrfMiddleware
from app.routes import auth, health, me


def create_app() -> FastAPI:
    app = FastAPI(title="Zeno API", docs_url="/api/v1/docs", openapi_url="/api/v1/openapi.json")
    app.add_middleware(CsrfMiddleware)
    register_error_handlers(app)
    for router in (health.router, auth.router, me.router):
        app.include_router(router, prefix="/api/v1")
    return app


app = create_app()
