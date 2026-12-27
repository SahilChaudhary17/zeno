import pytest
from httpx import AsyncClient

from app.custom_types.weather import WeatherReport
from app.services.weather import client as weather
from tests.test_onboarding_and_day import signup


@pytest.mark.parametrize(
    ("code", "condition"),
    [(0, "clear"), (3, "cloudy"), (45, "cloudy"), (61, "rain"), (75, "snow"), (95, "rain")],
)
def test_weather_codes(code: int, condition: str) -> None:
    assert weather.condition_for(code) == condition


async def test_weather_needs_login_and_rounds_the_location(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked: list[tuple[float, float]] = []

    async def fake(latitude: float, longitude: float) -> WeatherReport:
        asked.append((latitude, longitude))
        return WeatherReport(condition="rain", temperature_c=21.5, sunrise=390, sunset=1080)

    monkeypatch.setattr(weather, "_fetch", fake)
    weather._cache.clear()
    body = {"latitude": 12.97163, "longitude": 77.59456}
    assert (await client.post("/api/v1/weather", json=body)).status_code == 401
    await signup(client)
    res = await client.post("/api/v1/weather", json=body)
    assert res.json()["condition"] == "rain"
    await client.post("/api/v1/weather", json=body)
    assert asked == [(13.0, 77.6)]  # rounded, and the second call came from the cache
