from fastapi import APIRouter

from app.custom_types.auth import MeResponse, SettingsOut, UserOut
from app.custom_types.onboarding import OnboardingRequest
from app.middlewares.auth import CurrentUser, DbSession
from app.services.onboarding import service

router = APIRouter(prefix="/onboarding")


@router.post("/complete")
async def complete(data: OnboardingRequest, db: DbSession, user: CurrentUser) -> MeResponse:
    settings = await service.complete(db, user, data)
    return MeResponse(
        user=UserOut.model_validate(user), settings=SettingsOut.model_validate(settings)
    )
