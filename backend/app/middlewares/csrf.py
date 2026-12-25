"""CSRF header check (AGENTS.md §3 G6).

A cross-site page can't add a custom header without a CORS preflight, which we don't allow.
"""

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Receive, Scope, Send

from app.errors.exceptions import CsrfError
from app.errors.handlers import error_response

CSRF_HEADER = "x-zeno-csrf"
_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


class CsrfMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] == "http"
            and scope["method"] not in _SAFE_METHODS
            and Headers(scope=scope).get(CSRF_HEADER) != "1"
        ):
            response = error_response(CsrfError.status_code, CsrfError.code, CsrfError.message)
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)
