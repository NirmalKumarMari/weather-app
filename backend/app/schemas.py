"""Pydantic schemas: request validation and response shapes.

Design decision: database models (models.py) and API shapes (this file) are
kept separate. That lets us say, for example, that a user may update `note` and
`location` but may never send `temp_max`. RecordUpdate forbids extra fields, so
a request that tries to edit raw temperatures is rejected with a 422.
"""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .services.dates import validate_date_range

InputType = Literal["city", "postal_code", "coordinates", "landmark"]


# ---------- Locations ----------
class Location(BaseModel):
    name: str
    display_name: str
    latitude: float
    longitude: float
    country: str | None = None
    country_code: str | None = None
    admin1: str | None = None  # state / province / region
    timezone: str | None = None
    source: Literal["open-meteo", "nominatim", "coordinates"] = "open-meteo"


class GeocodeResult(BaseModel):
    query: str
    input_type: InputType
    best: Location
    alternatives: list[Location] = []
    # True when several plausible places share the name (e.g. "Springfield"),
    # so the UI can ask "Did you mean...?"
    ambiguous: bool = False
    # True when we had to fall back to fuzzy matching (e.g. a typo).
    fuzzy: bool = False


# ---------- Current weather / forecast ----------
class AirQuality(BaseModel):
    us_aqi: float | None = None
    category: str | None = None
    pm2_5: float | None = None
    pm10: float | None = None


class CurrentWeather(BaseModel):
    time: str
    temperature: float | None
    feels_like: float | None
    humidity: float | None
    precipitation: float | None
    weather_code: int | None
    description: str
    is_day: bool
    cloud_cover: float | None
    wind_speed: float | None
    wind_gusts: float | None
    wind_direction: float | None
    uv_index: float | None
    # Today's extremes, which give context to the "right now" values
    today_max: float | None = None
    today_min: float | None = None
    precipitation_probability: float | None = None
    sunrise: str | None = None
    sunset: str | None = None
    air_quality: AirQuality | None = None


class ForecastDay(BaseModel):
    date: date
    weather_code: int | None
    description: str
    temp_max: float | None
    temp_min: float | None
    precipitation_sum: float | None
    precipitation_probability: float | None
    wind_speed_max: float | None
    uv_index_max: float | None
    sunrise: str | None = None
    sunset: str | None = None


class TravelTip(BaseModel):
    icon: str
    category: Literal["pack", "health", "plan"]
    text: str


class CurrentResponse(BaseModel):
    location: Location
    geocode: GeocodeResult | None = None
    current: CurrentWeather
    tips: list[TravelTip]
    units: dict[str, str]


class ForecastResponse(BaseModel):
    location: Location
    days: list[ForecastDay]
    tips: list[TravelTip]
    units: dict[str, str]


# ---------- Saved records (CRUD) ----------
class RecordCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    location: str = Field(min_length=1, max_length=200, examples=["Paris, France"])
    start_date: date
    end_date: date
    note: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def _check_dates(self):
        validate_date_range(self.start_date, self.end_date)
        return self


class RecordUpdate(BaseModel):
    """Every field is optional (PATCH semantics). Temperatures are NOT editable."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    location: str | None = Field(default=None, min_length=1, max_length=200)
    start_date: date | None = None
    end_date: date | None = None
    note: str | None = Field(default=None, max_length=500)

    @field_validator("location")
    @classmethod
    def _not_blank(cls, v):
        if v is not None and not v.strip():
            raise ValueError("Location cannot be blank.")
        return v


class DailyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    date: date
    temp_max: float | None
    temp_min: float | None
    precipitation_sum: float | None
    weather_code: int | None
    description: str | None


class RecordSummary(BaseModel):
    days: int
    avg_max: float | None
    avg_min: float | None
    highest: float | None
    lowest: float | None
    total_precipitation: float | None
    rainy_days: int


class RecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    query: str
    input_type: str
    location_name: str
    display_name: str
    latitude: float
    longitude: float
    country: str | None
    timezone: str | None
    start_date: date
    end_date: date
    note: str | None
    created_at: datetime
    updated_at: datetime
    summary: RecordSummary | None = None


class RecordDetail(RecordRead):
    daily: list[DailyRead] = []
    tips: list[TravelTip] = []


class MapInfo(BaseModel):
    latitude: float
    longitude: float
    zoom: int
    label: str
    openstreetmap_url: str
    google_maps_url: str
    tile_url: str
    attribution: str


class Video(BaseModel):
    id: str
    title: str
    channel: str
    thumbnail: str | None
    url: str
    published_at: str | None = None


class VideosResponse(BaseModel):
    available: bool
    message: str | None = None
    query: str
    videos: list[Video] = []
