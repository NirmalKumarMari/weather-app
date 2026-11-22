"""Export endpoints: all records or a single one, in five formats."""
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlmodel import Session, select

from ..database import get_session
from ..models import WeatherRecord
from ..services.exporter import EXPORTERS, FORMATS
from .records import get_or_404

router = APIRouter(prefix="/api", tags=["export"])

Fmt = Literal["json", "csv", "xml", "md", "markdown", "pdf"]


def _file_response(records: list[WeatherRecord], fmt: str, stem: str) -> Response:
    media, ext = FORMATS[fmt]
    body = EXPORTERS[fmt](records)
    filename = f"{stem}-{datetime.now():%Y%m%d-%H%M%S}.{ext}"
    # Content-Disposition makes the browser download the file instead of showing it.
    return Response(content=body, media_type=media, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get("/export", summary="Export all saved records")
def export_all(format: Fmt = Query("json"), session: Session = Depends(get_session)):
    records = list(session.exec(select(WeatherRecord).order_by(WeatherRecord.id)).all())
    return _file_response(records, format, "weather-records")


@router.get("/records/{record_id}/export", summary="Export one saved record")
def export_one(record_id: int, format: Fmt = Query("json"), session: Session = Depends(get_session)):
    r = get_or_404(session, record_id)
    return _file_response([r], format, f"weather-record-{record_id}")
