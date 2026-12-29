"""Session cookie and the current-user dependency."""

from typing import Annotated

from fastapi import Cookie, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.configs.settings import get_settings
from app.errors.exceptions import NotAuthenticatedError
from app.orm.models import User
from app.orm.session import get_session
from app.services.auth import service

SESSION_COOKIE = "zeno_session"

DbSession = Annotated[AsyncSession, Depends(get_session)]
SessionToken = Annotated[str | None, Cookie(alias=SESSION_COOKIE)]


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=get_settings().session_ttl_days * 24 * 60 * 60,
        httponly=True,
        secure=True,
        samesite="lax",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, httponly=True, secure=True, samesite="lax")


async def require_user(db: DbSession, token: SessionToken = None) -> User:
    user = await service.get_user_for_token(db, token) if token else None
    if user is None:
        raise NotAuthenticatedError
    return user


CurrentUser = Annotated[User, Depends(require_user)]


async def optional_user(db: DbSession, token: SessionToken = None) -> User | None:
    """The signed-in user, or None: for pages a browser opens either way."""
    return await service.get_user_for_token(db, token) if token else None


MaybeUser = Annotated[User | None, Depends(optional_user)]
