from typing import Any

from fastapi import APIRouter, Response, status

from app.custom_types.account import AccountDelete, PasswordChange, SettingsUpdate
from app.custom_types.auth import MeResponse, SettingsOut, SignInMethodsOut, UserOut
from app.middlewares.auth import CurrentUser, DbSession, SessionToken, clear_session_cookie
from app.routes.google_auth import BindingCookie
from app.services.auth import google_signin
from app.services.auth import service as auth
from app.services.privacy import service

router = APIRouter()


@router.patch("/me/settings")
async def update_settings(data: SettingsUpdate, db: DbSession, user: CurrentUser) -> MeResponse:
    await service.update_settings(db, user, data)
    settings = await auth.get_user_settings(db, user)
    return MeResponse(
        user=UserOut.model_validate(user), settings=SettingsOut.model_validate(settings)
    )


@router.post("/me/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    data: PasswordChange,
    db: DbSession,
    user: CurrentUser,
    token: SessionToken = None,
    binding: BindingCookie = None,
) -> None:
    await service.change_password(
        db, user, data.current_password, data.new_password, token or "", binding
    )


@router.get("/me/sign-in-methods")
async def sign_in_methods(db: DbSession, user: CurrentUser) -> SignInMethodsOut:
    return await google_signin.methods(db, user)


@router.get("/privacy/export")
async def export(db: DbSession, user: CurrentUser) -> dict[str, Any]:
    return await service.export(db, user)


@router.delete("/privacy/account", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(
    data: AccountDelete, response: Response, db: DbSession, user: CurrentUser
) -> None:
    await service.delete_account(db, user, data.password)
    clear_session_cookie(response)
