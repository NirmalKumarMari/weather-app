"""CRUD for saved weather lookups ("trips").

CREATE  POST   /api/records          location + date range -> geocode, fetch, store
READ    GET    /api/records          list all (newest first)
READ    GET    /api/records/{id}     one record with its daily rows
UPDATE  PATCH  /api/records/{id}     location / dates / note (re-fetches if needed)
DELETE  DELETE /api/records/{id}     record + its daily rows (cascade)
"""
from fastapi import APIRouter, Depends, Query, Response
from sqlmodel import Session, select

from ..database import get_session
from ..errors import InvalidDateRangeError, RecordNotFoundError
from ..models import DailyWeather, WeatherRecord, utcnow
from ..schemas import RecordCreate, RecordDetail, RecordRead, RecordSummary, RecordUpdate
from ..services import geocoding, travel_tips, weather
from ..services.dates import validate_date_range

router = APIRouter(prefix="/api/records", tags=["records"])


def summarize(r: WeatherRecord) -> RecordSummary:
    highs = [d.temp_max for d in r.daily if d.temp_max is not None]
    lows = [d.temp_min for d in r.daily if d.temp_min is not None]
    precip = [d.precipitation_sum for d in r.daily if d.precipitation_sum is not None]
    avg = lambda xs: round(sum(xs) / len(xs), 1) if xs else None  # noqa: E731
    return RecordSummary(
        days=len(r.daily),
        avg_max=avg(highs),
        avg_min=avg(lows),
        highest=max(highs) if highs else None,
        lowest=min(lows) if lows else None,
        total_precipitation=round(sum(precip), 1) if precip else None,
        rainy_days=sum(1 for p in precip if p >= 1.0),
    )


def to_read(r: WeatherRecord) -> RecordRead:
    out = RecordRead.model_validate(r)
    out.summary = summarize(r)
    return out


def to_detail(r: WeatherRecord) -> RecordDetail:
    out = RecordDetail.model_validate(r)
    out.summary = summarize(r)
    out.tips = travel_tips.build_tips(daily_rows=r.daily)
    return out


def get_or_404(session: Session, record_id: int) -> WeatherRecord:
    r = session.get(WeatherRecord, record_id)
    if not r:
        raise RecordNotFoundError(f"No saved record with id {record_id}.", details={"id": record_id})
    return r


async def _apply_location(r: WeatherRecord, text: str) -> None:
    g = await geocoding.geocode(text)
    loc = g.best
    r.query = text
    r.input_type = g.input_type
    r.location_name = loc.name
    r.display_name = loc.display_name
    r.latitude, r.longitude = loc.latitude, loc.longitude
    r.country, r.timezone = loc.country, loc.timezone


async def _refetch_daily(r: WeatherRecord) -> None:
    rows = await weather.get_daily_range(r.latitude, r.longitude, r.start_date, r.end_date)
    r.daily.clear()  # delete-orphan cascade removes the old rows
    r.daily.extend(DailyWeather(**row) for row in rows)


@router.post("", response_model=RecordDetail, status_code=201)
async def create_record(body: RecordCreate, session: Session = Depends(get_session)):
    # Pydantic already validated the date range (see RecordCreate). Here we
    # validate the location by geocoding it, then fetch and store the weather.
    # External calls happen *before* anything is written, so a failed API call
    # never leaves a half-saved record.
    r = WeatherRecord(query="", input_type="", location_name="", display_name="", latitude=0, longitude=0, start_date=body.start_date, end_date=body.end_date, note=body.note)
    await _apply_location(r, body.location)
    await _refetch_daily(r)
    session.add(r)
    session.commit()
    session.refresh(r)
    return to_detail(r)


@router.get("", response_model=list[RecordRead])
def list_records(session: Session = Depends(get_session), q: str | None = Query(None, max_length=100, description="Filter by location text")):
    stmt = select(WeatherRecord).order_by(WeatherRecord.created_at.desc(), WeatherRecord.id.desc())
    if q:
        like = f"%{q}%"
        stmt = stmt.where(WeatherRecord.location_name.ilike(like) | WeatherRecord.display_name.ilike(like) | WeatherRecord.query.ilike(like))
    return [to_read(r) for r in session.exec(stmt).all()]


@router.get("/{record_id}", response_model=RecordDetail)
def get_record(record_id: int, session: Session = Depends(get_session)):
    return to_detail(get_or_404(session, record_id))


@router.patch("/{record_id}", response_model=RecordDetail)
@router.put("/{record_id}", response_model=RecordDetail, include_in_schema=False)
async def update_record(record_id: int, body: RecordUpdate, session: Session = Depends(get_session)):
    r = get_or_404(session, record_id)
    changes = body.model_dump(exclude_unset=True)

    # Validate the *merged* date range: the user may change only one end.
    new_start = changes.get("start_date") or r.start_date
    new_end = changes.get("end_date") or r.end_date
    try:
        validate_date_range(new_start, new_end)
    except ValueError as exc:
        raise InvalidDateRangeError(str(exc)) from exc

    location_changed = "location" in changes and changes["location"] != r.query
    dates_changed = (new_start, new_end) != (r.start_date, r.end_date)

    if location_changed:
        await _apply_location(r, changes["location"])
    r.start_date, r.end_date = new_start, new_end
    if location_changed or dates_changed:
        # Weather is derived data: it is re-fetched, never edited by hand.
        await _refetch_daily(r)
    if "note" in changes:
        r.note = changes["note"] or None

    r.updated_at = utcnow()
    session.add(r)
    session.commit()
    session.refresh(r)
    return to_detail(r)


@router.delete("/{record_id}", status_code=204)
def delete_record(record_id: int, session: Session = Depends(get_session)):
    session.delete(get_or_404(session, record_id))
    session.commit()
    return Response(status_code=204)
