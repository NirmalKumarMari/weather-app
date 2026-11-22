"""Database tables.

Design decision: a parent/child layout. One WeatherRecord is a saved lookup
(location + date range + note); it has one DailyWeather row per day. Keeping
days in their own table (instead of a JSON blob) means they can be queried,
exported row by row, and removed by the database's ON DELETE CASCADE.
"""
from datetime import date, datetime, timezone

from sqlalchemy import Column, ForeignKey, Integer
from sqlmodel import Field, Relationship, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class WeatherRecord(SQLModel, table=True):
    __tablename__ = "weather_records"

    id: int | None = Field(default=None, primary_key=True)
    # What the user typed, plus what we resolved it to.
    query: str = Field(max_length=200)
    input_type: str = Field(max_length=20)  # city / postal_code / coordinates / landmark
    location_name: str = Field(max_length=200)
    display_name: str = Field(max_length=400)
    latitude: float
    longitude: float
    country: str | None = Field(default=None, max_length=100)
    timezone: str | None = Field(default=None, max_length=64)

    start_date: date
    end_date: date
    note: str | None = Field(default=None, max_length=500)

    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

    daily: list["DailyWeather"] = Relationship(
        back_populates="record",
        sa_relationship_kwargs={"cascade": "all, delete-orphan", "order_by": "DailyWeather.date"},
    )


class DailyWeather(SQLModel, table=True):
    __tablename__ = "daily_weather"

    id: int | None = Field(default=None, primary_key=True)
    record_id: int = Field(sa_column=Column(Integer, ForeignKey("weather_records.id", ondelete="CASCADE"), index=True, nullable=False))
    date: date
    temp_max: float | None = None  # °C
    temp_min: float | None = None  # °C
    precipitation_sum: float | None = None  # mm
    weather_code: int | None = None
    description: str | None = None

    record: WeatherRecord | None = Relationship(back_populates="daily")
