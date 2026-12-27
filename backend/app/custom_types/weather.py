from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Condition = Literal["clear", "cloudy", "rain", "snow"]


class WeatherRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class WeatherReport(BaseModel):
    condition: Condition
    temperature_c: float
    # Minutes after local midnight at that place.
    sunrise: int
    sunset: int
