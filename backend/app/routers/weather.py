"""Live weather endpoints (nothing is saved here)."""
from fastapi import APIRouter, Query

from ..errors import AppError
from ..schemas import CurrentResponse, ForecastResponse, GeocodeResult, Location
from ..services import geocoding, travel_tips, weather

router = APIRouter(prefix="/api", tags=["weather"])


async def resolve_location(q: str | None, lat: float | None, lon: float | None) -> tuple[Location, GeocodeResult | None]:
    """Accept either free text (?q=) or exact coordinates (?lat=&lon=)."""
    if lat is not None and lon is not None:
        return await geocoding.reverse_geocode(lat, lon), None
    if q:
        g = await geocoding.geocode(q)
        return g.best, g
    raise AppError("Provide a location with ?q=... or ?lat=...&lon=...", status_code=422, code="VALIDATION_ERROR")


LatQ = Query(None, ge=-90, le=90, description="Latitude")
LonQ = Query(None, ge=-180, le=180, description="Longitude")
TextQ = Query(None, max_length=200, description="City, postal code, landmark or 'lat, lon'")


@router.get("/geocode", response_model=GeocodeResult, summary="Resolve any location text; returns best match + alternatives")
async def geocode(q: str = Query(..., min_length=1, max_length=200)):
    return await geocoding.geocode(q)


@router.get("/geocode/reverse", response_model=Location, summary="Name for browser GPS coordinates")
async def reverse(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180)):
    return await geocoding.reverse_geocode(lat, lon)


@router.get("/weather/current", response_model=CurrentResponse)
async def current(q: str | None = TextQ, lat: float | None = LatQ, lon: float | None = LonQ):
    loc, g = await resolve_location(q, lat, lon)
    cur = await weather.get_current(loc.latitude, loc.longitude)
    return CurrentResponse(location=loc, geocode=g, current=cur, tips=travel_tips.build_tips(current=cur), units=weather.UNITS)


@router.get("/weather/forecast", response_model=ForecastResponse)
async def forecast(q: str | None = TextQ, lat: float | None = LatQ, lon: float | None = LonQ, days: int = Query(5, ge=1, le=16)):
    loc, _ = await resolve_location(q, lat, lon)
    fc = await weather.get_forecast(loc.latitude, loc.longitude, days)
    return ForecastResponse(location=loc, days=fc, tips=travel_tips.build_tips(days=fc), units=weather.UNITS)


@router.get("/weather/overview", summary="Current + 5-day forecast + tips in one call (used by the home page)")
async def overview(q: str | None = TextQ, lat: float | None = LatQ, lon: float | None = LonQ):
    # One geocode, then both weather calls. Saves the UI a round trip and
    # lets the tips use current *and* forecast data together.
    loc, g = await resolve_location(q, lat, lon)
    cur = await weather.get_current(loc.latitude, loc.longitude)
    fc = await weather.get_forecast(loc.latitude, loc.longitude, 5)
    return {
        "location": loc,
        "geocode": g,
        "current": cur,
        "forecast": fc,
        "tips": travel_tips.build_tips(current=cur, days=fc),
        "units": weather.UNITS,
    }
