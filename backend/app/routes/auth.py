from fastapi import APIRouter, Response, status

from app.configs.countries import COUNTRIES
from app.configs.demo import DEMO_EMAIL, DEMO_PASSWORD
from app.custom_types.auth import (
    CountryOut,
    LoginRequest,
    MeResponse,
    SettingsOut,
    SignupRequest,
    UserOut,
)
from app.errors.exceptions import EmailTakenError
from app.middlewares.auth import (
    CurrentUser,
    DbSession,
    SessionToken,
    clear_session_cookie,
    set_session_cookie,
)
from app.services.auth import service
from app.services.demo import service as demo
from app.services.telemetry import service as telemetry

router = APIRouter(prefix="/auth")


def _signed_in(response: Response, result: service.AuthResult) -> MeResponse:
    set_session_cookie(response, result.token)
    return MeResponse(
        user=UserOut.model_validate(result.user),
        settings=SettingsOut.model_validate(result.settings),
    )


@router.get("/countries")
async def countries() -> list[CountryOut]:
    return [CountryOut(code=code, currency=c.currency) for code, c in COUNTRIES.items()]


@router.post("/signup", status_code=status.HTTP_201_CREATED)
async def signup(data: SignupRequest, response: Response, db: DbSession) -> MeResponse:
    if data.email == DEMO_EMAIL:  # made only by the demo itself
        raise EmailTakenError
    result = await service.signup(db, data)
    await telemetry.record_signup(db, result.user, data.attribution)
    return _signed_in(response, result)


@router.post("/login")
async def login(data: LoginRequest, response: Response, db: DbSession) -> MeResponse:
    if data.email == DEMO_EMAIL and data.password == DEMO_PASSWORD:
        await demo.prepare(db)  # made on first use, and refilled when stale
    return _signed_in(response, await service.login(db, data))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response, db: DbSession, token: SessionToken = None) -> None:
    if token:
        await service.logout(db, token)
    clear_session_cookie(response)


@router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
async def logout_all(response: Response, db: DbSession, user: CurrentUser) -> None:
    await service.logout_all(db, user)
    clear_session_cookie(response)
