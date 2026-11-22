"""Date-range rules, shared by the Pydantic schemas and the update endpoint.

The limits come from what Open-Meteo can actually serve:
  * Historical archive (ERA5 reanalysis) starts on 1940-01-01.
  * The forecast API goes up to 16 days ahead (today + 15).
We also cap a request at 31 days so one record stays a sensible size.
"""
from datetime import date, timedelta

ARCHIVE_START = date(1940, 1, 1)
MAX_FORECAST_DAYS = 16
MAX_RANGE_DAYS = 31
# The forecast API also serves the recent past (about 92 days back) with no
# reporting lag, while the archive lags a few days behind. So we only use the
# archive for older dates (a 90-day margin keeps us safely inside the window).
FORECAST_PAST_DAYS = 90


def today() -> date:
    """Wrapped in a function so tests can freeze 'today'."""
    return date.today()


def max_allowed_date() -> date:
    return today() + timedelta(days=MAX_FORECAST_DAYS - 1)


def validate_date_range(start: date, end: date) -> None:
    """Raise ValueError with a human-friendly message if the range is not usable."""
    if start > end:
        raise ValueError(f"Start date ({start}) must be on or before end date ({end}).")
    length = (end - start).days + 1
    if length > MAX_RANGE_DAYS:
        raise ValueError(f"Date range is {length} days; the maximum is {MAX_RANGE_DAYS} days.")
    if start < ARCHIVE_START:
        raise ValueError(f"Historical data is only available from {ARCHIVE_START} onwards.")
    limit = max_allowed_date()
    if end > limit:
        raise ValueError(f"Forecasts are only available up to {MAX_FORECAST_DAYS} days ahead (until {limit}).")


def split_range(start: date, end: date) -> tuple[tuple[date, date] | None, tuple[date, date] | None]:
    """Split a range into (archive part, forecast part). Either can be None.

    Design decision: a trip like "last week to next week" spans both APIs, so we
    fetch each half from the API that has it and merge the results.
    """
    cutoff = today() - timedelta(days=FORECAST_PAST_DAYS + 1)  # last day we read from the archive
    archive = (start, min(end, cutoff)) if start <= cutoff else None
    forecast = (max(start, cutoff + timedelta(days=1)), end) if end > cutoff else None
    return archive, forecast
