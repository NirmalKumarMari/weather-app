"""YouTube Data API v3: travel videos for a location.

Design decision: the key is optional. Without it (or if quota runs out) we
return `available: false` with a friendly message instead of an error, so the
rest of the location page keeps working.
"""
from ..config import get_settings
from ..errors import UpstreamError
from ..schemas import Video, VideosResponse
from .http import get_json

SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"


async def search_videos(location_label: str, max_results: int = 6) -> VideosResponse:
    query = f"{location_label} travel guide"
    key = get_settings().youtube_api_key.strip()
    if not key:
        return VideosResponse(
            available=False,
            query=query,
            message="Travel videos are turned off: no YouTube API key is set. Add YOUTUBE_API_KEY to your .env file to enable them.",
        )
    try:
        data = await get_json(
            SEARCH_URL,
            {"part": "snippet", "q": query, "type": "video", "maxResults": max_results, "safeSearch": "strict", "videoEmbeddable": "true", "key": key},
            service="YouTube",
        )
    except UpstreamError as exc:
        # Bad key, quota exceeded, or network trouble: degrade gracefully.
        return VideosResponse(available=False, query=query, message=f"Videos are unavailable right now ({exc.message})")

    videos = []
    for item in data.get("items", []):
        vid = (item.get("id") or {}).get("videoId")
        sn = item.get("snippet") or {}
        if not vid:
            continue
        thumbs = sn.get("thumbnails") or {}
        thumb = (thumbs.get("medium") or thumbs.get("default") or {}).get("url")
        videos.append(Video(id=vid, title=sn.get("title", ""), channel=sn.get("channelTitle", ""), thumbnail=thumb, url=f"https://www.youtube.com/watch?v={vid}", published_at=sn.get("publishedAt")))
    return VideosResponse(available=True, query=query, videos=videos, message=None if videos else "No videos found for this location.")
