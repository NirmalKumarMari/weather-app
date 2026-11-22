"""Extra API integrations: YouTube videos and map data for a location."""

from fastapi import APIRouter, Depends, Query
from sqlmodel import Session

from ..database import get_session
from ..schemas import MapInfo, VideosResponse
from ..services import youtube
from .records import get_or_404

router = APIRouter(prefix="/api", tags=["integrations"])


def build_map(lat: float, lon: float, label: str, input_type: str = "city") -> MapInfo:
    # Landmarks and exact coordinates deserve a closer zoom than a whole city.
    zoom = 15 if input_type in ("landmark", "coordinates") else 11
    return MapInfo(
        latitude=lat,
        longitude=lon,
        zoom=zoom,
        label=label,
        openstreetmap_url=f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map={zoom}/{lat}/{lon}",
        google_maps_url=f"https://www.google.com/maps/search/?api=1&query={lat},{lon}",
        tile_url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
        attribution="&copy; OpenStreetMap contributors",
    )


@router.get("/records/{record_id}/videos", response_model=VideosResponse)
async def record_videos(record_id: int, session: Session = Depends(get_session)):
    r = get_or_404(session, record_id)
    label = r.location_name if not r.country or r.country in r.location_name else f"{r.location_name} {r.country}"
    return await youtube.search_videos(label)


@router.get("/records/{record_id}/map", response_model=MapInfo)
def record_map(record_id: int, session: Session = Depends(get_session)):
    r = get_or_404(session, record_id)
    return build_map(r.latitude, r.longitude, r.display_name, r.input_type)


@router.get("/videos", response_model=VideosResponse, summary="Videos for any location label (used for live searches)")
async def videos(location: str = Query(..., min_length=1, max_length=200)):
    return await youtube.search_videos(location)


@router.get("/map", response_model=MapInfo, summary="Map data for coordinates")
def map_for(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180), label: str = Query("Selected location", max_length=300)):
    return build_map(lat, lon, label)
