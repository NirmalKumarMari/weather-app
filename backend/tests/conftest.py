"""Shared test fixtures.

* An in-memory SQLite database per test (StaticPool keeps one connection, so
  the tables survive across requests within the test).
* 'today' is frozen to 2026-06-15 so date-range rules are deterministic.
* Every external API is mocked with respx: tests never touch the network.
"""
from datetime import date, timedelta

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app import models  # noqa: F401
from app.config import get_settings
from app.database import get_session
from app.main import app
from app.services import dates, geocoding

FROZEN_TODAY = date(2026, 6, 15)


@pytest.fixture(autouse=True)
def frozen_today(monkeypatch):
    monkeypatch.setattr(dates, "today", lambda: FROZEN_TODAY)
    return FROZEN_TODAY


@pytest.fixture(autouse=True)
def _clean_state(monkeypatch):
    geocoding.clear_cache()
    monkeypatch.setattr(get_settings(), "youtube_api_key", "")
    monkeypatch.setattr("app.services.http.asyncio.sleep", _no_sleep)  # don't slow tests on retries
    yield
    geocoding.clear_cache()


async def _no_sleep(_):
    return None


@pytest.fixture
def engine():
    eng = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(eng, "connect")
    def _fk(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")

    SQLModel.metadata.create_all(eng)
    return eng


@pytest.fixture
def client(engine):
    def _session():
        with Session(engine) as s:
            yield s

    app.dependency_overrides[get_session] = _session
    # Not using `with TestClient(...)` so the app's lifespan (which creates the real DB file) is skipped.
    yield TestClient(app)
    app.dependency_overrides.clear()


# ---------- Fake upstream data ----------
CITIES = {
    "paris": [
        {"id": 1, "name": "Paris", "latitude": 48.85, "longitude": 2.35, "country": "France", "country_code": "FR", "admin1": "Île-de-France", "timezone": "Europe/Paris", "population": 2138551},
        {"id": 2, "name": "Paris", "latitude": 33.66, "longitude": -95.55, "country": "United States", "country_code": "US", "admin1": "Texas", "timezone": "America/Chicago", "population": 25171},
    ],
    "springfield": [
        {"id": 10, "name": "Springfield", "latitude": 37.21, "longitude": -93.29, "country": "United States", "country_code": "US", "admin1": "Missouri", "population": 169176},
        {"id": 11, "name": "Springfield", "latitude": 39.80, "longitude": -89.64, "country": "United States", "country_code": "US", "admin1": "Illinois", "population": 116250},
    ],
    "london": [{"id": 20, "name": "London", "latitude": 51.51, "longitude": -0.13, "country": "United Kingdom", "country_code": "GB", "admin1": "England", "timezone": "Europe/London", "population": 8961989}],
    "lond": [{"id": 20, "name": "London", "latitude": 51.51, "longitude": -0.13, "country": "United Kingdom", "country_code": "GB", "admin1": "England", "timezone": "Europe/London", "population": 8961989}],
    "tokyo": [{"id": 30, "name": "Tokyo", "latitude": 35.69, "longitude": 139.69, "country": "Japan", "country_code": "JP", "timezone": "Asia/Tokyo", "population": 9733276}],
}

NOMINATIM = {
    "eiffel tower": [{"lat": "48.8582", "lon": "2.2945", "name": "Eiffel Tower", "display_name": "Eiffel Tower, Paris, France", "category": "man_made", "type": "tower", "addresstype": "man_made", "address": {"country": "France", "country_code": "fr", "state": "Île-de-France"}}],
    "10001": [
        {"lat": "40.75", "lon": "-73.99", "name": "10001", "display_name": "10001, Manhattan, New York, United States", "category": "place", "type": "postcode", "address": {"postcode": "10001", "country": "United States", "country_code": "us"}},
        {"lat": "47.19", "lon": "2.63", "name": "10001", "display_name": "10001, Troyes, France", "category": "place", "type": "postcode", "address": {"postcode": "10001", "country": "France", "country_code": "fr"}},
    ],
}


def _om_geocode(request: httpx.Request):
    name = request.url.params.get("name", "").lower()
    return httpx.Response(200, json={"results": CITIES[name]} if name in CITIES else {"generationtime_ms": 0.1})


def _nominatim_search(request: httpx.Request):
    q = request.url.params.get("q", "").lower()
    return httpx.Response(200, json=NOMINATIM.get(q, []))


def _nominatim_reverse(request: httpx.Request):
    lat, lon = request.url.params["lat"], request.url.params["lon"]
    return httpx.Response(200, json={"lat": lat, "lon": lon, "name": "Seattle", "display_name": "Seattle, Washington, United States", "address": {"city": "Seattle", "country": "United States", "country_code": "us", "state": "Washington"}})


def _daily_payload(start: date, end: date, offset: float = 0.0) -> dict:
    days = [(start + timedelta(days=i)) for i in range((end - start).days + 1)]
    n = len(days)
    return {
        "daily": {
            "time": [d.isoformat() for d in days],
            "temperature_2m_max": [20.0 + i + offset for i in range(n)],
            "temperature_2m_min": [10.0 + i + offset for i in range(n)],
            "precipitation_sum": [0.0 if i % 2 else 3.5 for i in range(n)],
            "weather_code": [61 if i % 2 == 0 else 1 for i in range(n)],
            "precipitation_probability_max": [70 if i % 2 == 0 else 10 for i in range(n)],
            "wind_speed_10m_max": [15.0] * n,
            "uv_index_max": [7.0] * n,
            "sunrise": [f"{d}T05:30" for d in days],
            "sunset": [f"{d}T20:45" for d in days],
        }
    }


def _forecast(request: httpx.Request):
    p = request.url.params
    if "current" in p:
        payload = _daily_payload(FROZEN_TODAY, FROZEN_TODAY)
        payload["current"] = {"time": "2026-06-15T12:00", "temperature_2m": 24.0, "apparent_temperature": 29.0, "relative_humidity_2m": 80, "is_day": 1, "precipitation": 0.0, "weather_code": 2, "cloud_cover": 40, "wind_speed_10m": 12.0, "wind_direction_10m": 200, "wind_gusts_10m": 25.0, "uv_index": 8.0}
        return httpx.Response(200, json=payload)
    if "start_date" in p:
        return httpx.Response(200, json=_daily_payload(date.fromisoformat(p["start_date"]), date.fromisoformat(p["end_date"])))
    days = int(p.get("forecast_days", 5))
    return httpx.Response(200, json=_daily_payload(FROZEN_TODAY, FROZEN_TODAY + timedelta(days=days - 1)))


def _archive(request: httpx.Request):
    p = request.url.params
    return httpx.Response(200, json=_daily_payload(date.fromisoformat(p["start_date"]), date.fromisoformat(p["end_date"]), offset=-5))


@pytest.fixture
def mock_apis():
    """Routes for every external host. Tests can override a route, e.g.
    `mock_apis.routes["forecast"].mock(side_effect=httpx.ReadTimeout("slow"))`."""
    with respx.mock(assert_all_called=False) as router:
        router.get("https://geocoding-api.open-meteo.com/v1/search", name="om_geocode").mock(side_effect=_om_geocode)
        router.get("https://nominatim.openstreetmap.org/search", name="nominatim").mock(side_effect=_nominatim_search)
        router.get("https://nominatim.openstreetmap.org/reverse", name="reverse").mock(side_effect=_nominatim_reverse)
        router.get("https://api.open-meteo.com/v1/forecast", name="forecast").mock(side_effect=_forecast)
        router.get("https://archive-api.open-meteo.com/v1/archive", name="archive").mock(side_effect=_archive)
        router.get("https://air-quality-api.open-meteo.com/v1/air-quality", name="air").mock(return_value=httpx.Response(200, json={"current": {"us_aqi": 120, "pm2_5": 40.0, "pm10": 55.0}}))
        router.get("https://www.googleapis.com/youtube/v3/search", name="youtube").mock(
            return_value=httpx.Response(200, json={"items": [{"id": {"videoId": "abc123"}, "snippet": {"title": "Paris travel guide", "channelTitle": "Travel Co", "thumbnails": {"medium": {"url": "https://i.ytimg.com/vi/abc123/mqdefault.jpg"}}, "publishedAt": "2025-01-01T00:00:00Z"}}]})
        )
        yield router
