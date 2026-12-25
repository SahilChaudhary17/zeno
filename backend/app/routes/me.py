from fastapi import APIRouter

from app.custom_types.auth import MeResponse, SettingsOut, UserOut
from app.middlewares.auth import CurrentUser, DbSession
from app.services.auth import service

router = APIRouter()


@router.get("/me")
async def me(db: DbSession, user: CurrentUser) -> MeResponse:
    settings = await service.get_user_settings(db, user)
    return MeResponse(
        user=UserOut.model_validate(user), settings=SettingsOut.model_validate(settings)
    )
