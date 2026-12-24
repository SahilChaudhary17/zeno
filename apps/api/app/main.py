from fastapi import FastAPI

from app.routes import health


def create_app() -> FastAPI:
    app = FastAPI(title="Zeno API", docs_url="/api/v1/docs", openapi_url="/api/v1/openapi.json")
    app.include_router(health.router, prefix="/api/v1")
    return app


app = create_app()
