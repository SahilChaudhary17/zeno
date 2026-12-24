from fastapi import APIRouter
from pydantic import BaseModel

from app.configs.settings import get_settings

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    mock: bool


@router.get("/health")
async def health() -> HealthResponse:
    return HealthResponse(status="ok", mock=get_settings().sarvam_mock)
