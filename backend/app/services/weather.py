"""Open-Meteo weather calls: current conditions, 5-day forecast and date ranges.

All values are metric (°C, km/h, mm); the frontend converts to °F if the
user wants. `timezone=auto` makes Open-Meteo return times local to the place,
which is what a traveler cares about (e.g. sunset in Tokyo, not in UTC).
"""
from datetime import date

from ..errors import UpstreamError
from ..schemas import AirQuality, CurrentWeather, ForecastDay
from .dates import split_range
from .http import get_json
from .weather_codes import aqi_category, describe

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

UNITS = {"temperature": "°C", "wind_speed": "km/h", "precipitation": "mm", "humidity": "%"}

CURRENT_FIELDS = "temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,weather_code,cloud_cover,wind_speed_10m,wind_direction_10m,wind_gusts_10m,uv_index"
FORECAST_DAILY = "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max,uv_index_max,sunrise,sunset"
RANGE_DAILY = "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum"


def _at(values: list | None, i: int):
    return values[i] if values and i < len(values) else None


async def get_air_quality(lat: float, lon: float) -> AirQuality | None:
    """Optional extra. If the air-quality API is down we still show the weather."""
    try:
        data = await get_json(AIR_QUALITY_URL, {"latitude": lat, "longitude": lon, "current": "us_aqi,pm2_5,pm10"}, service="Open-Meteo air quality")
    except UpstreamError:
        return None
    cur = data.get("current") or {}
    aqi = cur.get("us_aqi")
    return AirQuality(us_aqi=aqi, category=aqi_category(aqi), pm2_5=cur.get("pm2_5"), pm10=cur.get("pm10"))


async def get_current(lat: float, lon: float) -> CurrentWeather:
    data = await get_json(
        FORECAST_URL,
        {"latitude": lat, "longitude": lon, "current": CURRENT_FIELDS, "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset", "timezone": "auto", "forecast_days": 1},
        service="Open-Meteo forecast",
    )
    c = data.get("current")
    if not c:
        raise UpstreamError("Open-Meteo returned no current weather for this location.", details={"service": "Open-Meteo forecast"})
    d = data.get("daily") or {}
    return CurrentWeather(
        time=c.get("time", ""),
        temperature=c.get("temperature_2m"),
        feels_like=c.get("apparent_temperature"),
        humidity=c.get("relative_humidity_2m"),
        precipitation=c.get("precipitation"),
        weather_code=c.get("weather_code"),
        description=describe(c.get("weather_code")),
        is_day=bool(c.get("is_day", 1)),
        cloud_cover=c.get("cloud_cover"),
        wind_speed=c.get("wind_speed_10m"),
        wind_gusts=c.get("wind_gusts_10m"),
        wind_direction=c.get("wind_direction_10m"),
        uv_index=c.get("uv_index"),
        today_max=_at(d.get("temperature_2m_max"), 0),
        today_min=_at(d.get("temperature_2m_min"), 0),
        precipitation_probability=_at(d.get("precipitation_probability_max"), 0),
        sunrise=_at(d.get("sunrise"), 0),
        sunset=_at(d.get("sunset"), 0),
        air_quality=await get_air_quality(lat, lon),
    )


async def get_forecast(lat: float, lon: float, days: int = 5) -> list[ForecastDay]:
    data = await get_json(
        FORECAST_URL,
        {"latitude": lat, "longitude": lon, "daily": FORECAST_DAILY, "timezone": "auto", "forecast_days": days},
        service="Open-Meteo forecast",
    )
    d = data.get("daily") or {}
    out = []
    for i, day in enumerate(d.get("time") or []):
        code = _at(d.get("weather_code"), i)
        out.append(
            ForecastDay(
                date=date.fromisoformat(day),
                weather_code=code,
                description=describe(code),
                temp_max=_at(d.get("temperature_2m_max"), i),
                temp_min=_at(d.get("temperature_2m_min"), i),
                precipitation_sum=_at(d.get("precipitation_sum"), i),
                precipitation_probability=_at(d.get("precipitation_probability_max"), i),
                wind_speed_max=_at(d.get("wind_speed_10m_max"), i),
                uv_index_max=_at(d.get("uv_index_max"), i),
                sunrise=_at(d.get("sunrise"), i),
                sunset=_at(d.get("sunset"), i),
            )
        )
    return out


async def _daily_from(url: str, service: str, lat: float, lon: float, start: date, end: date) -> list[dict]:
    data = await get_json(
        url,
        {"latitude": lat, "longitude": lon, "start_date": start.isoformat(), "end_date": end.isoformat(), "daily": RANGE_DAILY, "timezone": "auto"},
        service=service,
    )
    d = data.get("daily") or {}
    rows = []
    for i, day in enumerate(d.get("time") or []):
        code = _at(d.get("weather_code"), i)
        rows.append(
            {
                "date": date.fromisoformat(day),
                "temp_max": _at(d.get("temperature_2m_max"), i),
                "temp_min": _at(d.get("temperature_2m_min"), i),
                "precipitation_sum": _at(d.get("precipitation_sum"), i),
                "weather_code": code,
                "description": describe(code) if code is not None else None,
            }
        )
    return rows


async def get_daily_range(lat: float, lon: float, start: date, end: date) -> list[dict]:
    """Daily min/max temperature etc. for every day in [start, end].

    Past dates come from the historical archive, recent and future dates come
    from the forecast API; a range that spans both is fetched in two parts.
    """
    archive_part, forecast_part = split_range(start, end)
    rows: list[dict] = []
    if archive_part:
        rows += await _daily_from(ARCHIVE_URL, "Open-Meteo historical archive", lat, lon, *archive_part)
    if forecast_part:
        rows += await _daily_from(FORECAST_URL, "Open-Meteo forecast", lat, lon, *forecast_part)
    if not rows:
        raise UpstreamError("Open-Meteo returned no data for this date range.", details={"service": "Open-Meteo"})
    rows.sort(key=lambda r: r["date"])
    return rows
