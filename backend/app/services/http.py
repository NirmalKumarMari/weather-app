"""One place to call third-party APIs.

Design decision: every outbound request goes through `get_json`, which turns
httpx's many exception types into two errors of our own (UpstreamTimeoutError
-> 504, UpstreamError -> 502). The routers never have to know about httpx.
"""
import asyncio
from typing import Any

import httpx

from ..config import get_settings
from ..errors import UpstreamError, UpstreamTimeoutError


async def get_json(url: str, params: dict[str, Any] | None = None, *, service: str, headers: dict | None = None) -> Any:
    settings = get_settings()
    base_headers = {"User-Agent": settings.user_agent, "Accept": "application/json"}
    if headers:
        base_headers.update(headers)
    try:
        async with httpx.AsyncClient(timeout=settings.http_timeout, headers=base_headers) as client:
            resp = await _get_with_retry(client, url, params)
            resp.raise_for_status()
            return resp.json()
    except httpx.TimeoutException as exc:
        raise UpstreamTimeoutError(f"{service} took too long to respond. Please try again in a moment.", details={"service": service}) from exc
    except httpx.HTTPStatusError as exc:
        reason = (_extract_reason(exc.response) or "").rstrip(". ")
        if exc.response.status_code == 429:
            # The free API's rate limit: tell the user it's temporary, not their fault.
            raise UpstreamError(
                f"{service} is rate-limiting requests right now{': ' + reason if reason else ''}. Please try again later.",
                details={"service": service, "status": 429},
                status_code=503,
                code="UPSTREAM_RATE_LIMITED",
            ) from exc
        raise UpstreamError(
            f"{service} returned an error ({exc.response.status_code}){': ' + reason if reason else ''}.",
            details={"service": service, "status": exc.response.status_code},
        ) from exc
    except (httpx.RequestError, ValueError) as exc:  # ValueError: response was not JSON
        raise UpstreamError(f"Could not reach {service}. Check your connection and try again.", details={"service": service}) from exc


RETRIES = 1  # one retry is enough to ride out a dropped connection without making users wait long
RETRY_STATUSES = {502, 503, 504}


async def _get_with_retry(client: httpx.AsyncClient, url: str, params: dict | None) -> httpx.Response:
    """Retry once on transient failures (network blips, 502/503/504). Never retry 4xx."""
    for attempt in range(RETRIES + 1):
        try:
            resp = await client.get(url, params=params)
            if resp.status_code in RETRY_STATUSES and attempt < RETRIES:
                await asyncio.sleep(0.5)
                continue
            return resp
        except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError):
            if attempt >= RETRIES:
                raise
            await asyncio.sleep(0.5)
    raise AssertionError("unreachable")


def _extract_reason(resp: httpx.Response) -> str | None:
    try:
        data = resp.json()
    except ValueError:
        return None
    if isinstance(data, dict):
        # Open-Meteo: {"error": true, "reason": "..."}; Google: {"error": {"message": "..."}}
        if isinstance(data.get("reason"), str):
            return data["reason"]
        err = data.get("error")
        if isinstance(err, dict) and isinstance(err.get("message"), str):
            return err["message"]
    return None
