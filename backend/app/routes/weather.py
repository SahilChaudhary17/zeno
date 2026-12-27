"""Live weather for the banners. POST, so the location never appears in a URL or log."""

from fastapi import APIRouter

from app.custom_types.weather import WeatherReport, WeatherRequest
from app.middlewares.auth import CurrentUser
from app.services.weather import client

router = APIRouter(prefix="/weather")


@router.post("")
async def current_weather(body: WeatherRequest, user: CurrentUser) -> WeatherReport:
    return await client.current(body.latitude, body.longitude)
