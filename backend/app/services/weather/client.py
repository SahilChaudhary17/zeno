"""Current weather from Open-Meteo (https://open-meteo.com/en/docs; CC BY 4.0, non-commercial).

The location is rounded to about 11 km before it leaves this server, is kept only in this
process's short-lived cache, and is never stored or logged.
"""

import logging
import time

import httpx

from app.custom_types.weather import Condition, WeatherReport
from app.errors.exceptions import WeatherUnavailableError

URL = "https://api.open-meteo.com/v1/forecast"
CACHE_SECONDS = 900
MAX_PLACES = 500

# httpx logs every request URL at INFO, which would put the location in the logs.
logging.getLogger("httpx").setLevel(logging.WARNING)

_cache: dict[tuple[float, float], tuple[float, WeatherReport]] = {}


def condition_for(code: int) -> Condition:
    """Group a WMO weather code into what the banner can draw."""
    if code <= 1:
        return "clear"
    if code <= 48:  # partly cloudy, overcast, fog
        return "cloudy"
    if 71 <= code <= 77 or code in (85, 86):
        return "snow"
    return "rain"  # drizzle, rain, showers, thunderstorm


def _minutes(local_iso: str) -> int:
    hours, minutes = local_iso.split("T")[1].split(":")[:2]
    return int(hours) * 60 + int(minutes)


async def _fetch(latitude: float, longitude: float) -> WeatherReport:
    params: dict[str, str | float | int] = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,weather_code",
        "daily": "sunrise,sunset",
        "timezone": "auto",
        "forecast_days": 1,
    }
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get(URL, params=params)
        response.raise_for_status()
        data = response.json()
        return WeatherReport(
            condition=condition_for(int(data["current"]["weather_code"])),
            temperature_c=data["current"]["temperature_2m"],
            sunrise=_minutes(data["daily"]["sunrise"][0]),
            sunset=_minutes(data["daily"]["sunset"][0]),
        )
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as error:
        raise WeatherUnavailableError from error


async def current(latitude: float, longitude: float) -> WeatherReport:
    place = (round(latitude, 1), round(longitude, 1))
    cached = _cache.get(place)
    if cached and time.monotonic() - cached[0] < CACHE_SECONDS:
        return cached[1]
    report = await _fetch(*place)
    if len(_cache) >= MAX_PLACES:
        _cache.clear()
    _cache[place] = (time.monotonic(), report)
    return report
