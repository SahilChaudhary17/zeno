"""Sign in with Google. `/start` and `/callback` are browser navigations, so they answer with
redirects to the app (errors as `?google_error=<code>`); the rest are JSON calls."""

from typing import Annotated

from fastapi import APIRouter, Cookie, Response, status
from fastapi.responses import RedirectResponse

from app.configs.settings import get_settings
from app.custom_types.auth import (
    GoogleIntent,
    GoogleLinkRequest,
    GooglePendingOut,
    GoogleSignupRequest,
    GoogleUnlinkRequest,
    MeResponse,
    SettingsOut,
    UserOut,
)
from app.errors.exceptions import AppError, GoogleUnavailableError, NotAuthenticatedError
from app.middlewares.auth import CurrentUser, DbSession, MaybeUser, set_session_cookie
from app.services.auth import google, google_signin
from app.services.auth.service import AuthResult

router = APIRouter(prefix="/auth/google")

BINDING_COOKIE = "zeno_google"
_BINDING_MAX_AGE = 30 * 60  # covers Google's step and the pending one after it
_BINDING_PATH = "/api/v1"  # also read by /me/password, for a first password
BindingCookie = Annotated[str | None, Cookie(alias=BINDING_COOKIE)]


def _to_app(path: str) -> RedirectResponse:
    """A redirect into the app. Never cached: it may carry a new session."""
    response = RedirectResponse(get_settings().public_origin.rstrip("/") + path, status_code=303)
    response.headers["Cache-Control"] = "no-store"
    return response


def _signed_in(response: Response, result: AuthResult) -> MeResponse:
    set_session_cookie(response, result.token)
    return MeResponse(
        user=UserOut.model_validate(result.user),
        settings=SettingsOut.model_validate(result.settings),
    )


@router.get("/start")
async def start(
    db: DbSession,
    user: MaybeUser,
    intent: GoogleIntent = "signin",
    binding: BindingCookie = None,
) -> RedirectResponse:
    home = google_signin.HOME[intent]
    try:
        url, binding = await google_signin.start(db, intent, user, binding)
    except NotAuthenticatedError:
        return _to_app("/login")
    except GoogleUnavailableError:
        return _to_app(f"{home}?google_error=unavailable")
    except AppError:
        return _to_app(f"{home}?google_error=busy")
    response = RedirectResponse(url, status_code=303)
    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(
        BINDING_COOKIE,
        binding,
        max_age=_BINDING_MAX_AGE,
        path=_BINDING_PATH,
        httponly=True,
        secure=True,
        samesite="lax",  # sent on Google's top-level redirect back, not on cross-site posts
    )
    return response


@router.get("/callback")
async def callback(
    db: DbSession,
    user: MaybeUser,
    state: str | None = None,
    code: str | None = None,
    error: str | None = None,
    iss: str | None = None,
    binding: BindingCookie = None,
) -> RedirectResponse:
    if iss is not None and iss not in google.ISSUERS:  # RFC 9207: not from Google
        code, error = None, "wrong_issuer"
    outcome = await google_signin.callback(
        db, binding=binding, state=state, code=code, error=error, user=user
    )
    response = _to_app(outcome.redirect)
    if outcome.session_token:
        set_session_cookie(response, outcome.session_token)
    return response


@router.get("/pending")
async def pending(db: DbSession, binding: BindingCookie = None) -> GooglePendingOut:
    return await google_signin.pending(db, binding)


@router.post("/link")
async def link(
    data: GoogleLinkRequest, response: Response, db: DbSession, binding: BindingCookie = None
) -> MeResponse:
    return _signed_in(response, await google_signin.link_with_password(db, binding, data.password))


@router.post("/signup", status_code=status.HTTP_201_CREATED)
async def signup(
    data: GoogleSignupRequest, response: Response, db: DbSession, binding: BindingCookie = None
) -> MeResponse:
    return _signed_in(response, await google_signin.finish_signup(db, binding, data))


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def unlink(data: GoogleUnlinkRequest, db: DbSession, user: CurrentUser) -> None:
    await google_signin.unlink(db, user, data.password)
