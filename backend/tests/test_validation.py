"""Pure validation rules: input-type detection and date ranges."""
from datetime import date

import pytest
from pydantic import ValidationError

from app.schemas import RecordCreate, RecordUpdate
from app.services.dates import split_range, validate_date_range
from app.services.geocoding import detect_input_type, parse_coordinates


@pytest.mark.parametrize(
    "text,expected",
    [
        ("47.6, -122.3", "coordinates"),
        ("(40.7128,-74.0060)", "coordinates"),
        ("-33.86 151.21", "coordinates"),
        ("10001", "postal_code"),
        ("10001-1234", "postal_code"),
        ("SW1A 1AA", "postal_code"),
        ("K1A 0B1", "postal_code"),
        ("600001", "postal_code"),
        ("Paris", "place"),
        ("Eiffel Tower", "place"),
        ("Paris, Texas", "place"),
        ("95, 200", "place"),  # out of lat/lon range, so not coordinates
    ],
)
def test_detect_input_type(text, expected):
    assert detect_input_type(text) == expected


def test_parse_coordinates_rejects_out_of_range():
    assert parse_coordinates("91, 10") is None
    assert parse_coordinates("10, 181") is None
    assert parse_coordinates("45.5, -73.6") == (45.5, -73.6)


# frozen today = 2026-06-15 (see conftest)
@pytest.mark.parametrize(
    "start,end,msg",
    [
        (date(2026, 6, 10), date(2026, 6, 1), "on or before"),
        (date(2026, 1, 1), date(2026, 2, 15), "maximum is 31"),
        (date(1939, 12, 1), date(1939, 12, 5), "1940"),
        (date(2026, 6, 25), date(2026, 7, 5), "16 days ahead"),
    ],
)
def test_invalid_date_ranges(start, end, msg):
    with pytest.raises(ValueError, match=msg):
        validate_date_range(start, end)


def test_valid_date_ranges():
    validate_date_range(date(2026, 6, 15), date(2026, 6, 15))  # single day
    validate_date_range(date(2026, 5, 20), date(2026, 6, 19))  # exactly 31 days
    validate_date_range(date(2026, 6, 20), date(2026, 6, 30))  # last allowed forecast day
    validate_date_range(date(1940, 1, 1), date(1940, 1, 31))  # first archive day


def test_split_range_uses_archive_only_for_old_dates():
    archive, forecast = split_range(date(2020, 1, 1), date(2020, 1, 10))
    assert archive == (date(2020, 1, 1), date(2020, 1, 10)) and forecast is None

    archive, forecast = split_range(date(2026, 6, 10), date(2026, 6, 20))
    assert archive is None and forecast == (date(2026, 6, 10), date(2026, 6, 20))

    # Spans the boundary (cutoff = today - 91 days = 2026-03-16)
    archive, forecast = split_range(date(2026, 3, 10), date(2026, 3, 20))
    assert archive == (date(2026, 3, 10), date(2026, 3, 16))
    assert forecast == (date(2026, 3, 17), date(2026, 3, 20))


def test_record_create_schema():
    ok = RecordCreate(location="  Paris  ", start_date="2026-06-01", end_date="2026-06-05")
    assert ok.location == "Paris"
    with pytest.raises(ValidationError):
        RecordCreate(location="", start_date="2026-06-01", end_date="2026-06-05")
    with pytest.raises(ValidationError):
        RecordCreate(location="Paris", start_date="2026-02-30", end_date="2026-03-01")  # not a real date
    with pytest.raises(ValidationError):
        RecordCreate(location="Paris", start_date="2026-06-05", end_date="2026-06-01")


def test_record_update_forbids_temperature_edits():
    with pytest.raises(ValidationError, match="Extra inputs"):
        RecordUpdate(temp_max=40)
    with pytest.raises(ValidationError):
        RecordUpdate(location="   ")
    assert RecordUpdate(note="hi").model_dump(exclude_unset=True) == {"note": "hi"}
