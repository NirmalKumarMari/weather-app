"""Turn whatever the user typed into a latitude/longitude.

Strategy (and why):
1. GPS coordinates ("47.6, -122.3") are parsed locally, with no API call needed
   for the weather. We still reverse-geocode them to get a friendly name.
2. Postal codes go to Nominatim (OpenStreetMap), which indexes postcodes
   worldwide; Open-Meteo's geocoder is name-based.
3. Everything else (cities, towns, landmarks) goes to Open-Meteo's geocoder
   first because it returns population and timezone, which help ranking. If it
   finds nothing, or nothing that really matches, we fall back to Nominatim,
   which knows landmarks like "Eiffel Tower" or "Golden Gate Bridge".
4. If both come back empty we try a cheap fuzzy pass: search shorter prefixes
   of the name and rank them by string similarity. That fixes typos such as
   "Pariss" or "Londn".
"""
import math
import re
import time
from difflib import SequenceMatcher

from ..errors import LocationNotFoundError, UpstreamError
from ..schemas import GeocodeResult, Location
from .http import get_json

OPEN_METEO_GEOCODE = "https://geocoding-api.open-meteo.com/v1/search"
NOMINATIM_SEARCH = "https://nominatim.openstreetmap.org/search"
NOMINATIM_REVERSE = "https://nominatim.openstreetmap.org/reverse"

_COORD_RE = re.compile(r"^\s*\(?\s*(-?\d{1,3}(?:\.\d+)?)\s*[,;\s]\s*(-?\d{1,3}(?:\.\d+)?)\s*\)?\s*$")
_POSTAL_RES = [
    re.compile(r"^\d{3,6}(?:-\d{3,4})?$"),  # US ZIP / ZIP+4, India PIN, most EU codes, Japan
    re.compile(r"^[A-Z]\d[A-Z][ -]?\d[A-Z]\d$", re.I),  # Canada: K1A 0B1
    re.compile(r"^[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}$", re.I),  # UK: SW1A 1AA
    re.compile(r"^\d{4}\s?[A-Z]{2}$", re.I),  # Netherlands: 1012 AB
]

# Small in-memory cache: geocoding results rarely change, and Nominatim asks
# clients to stay under 1 request/second.
_CACHE: dict[str, tuple[float, GeocodeResult]] = {}
_CACHE_TTL = 60 * 60


def detect_input_type(query: str) -> str:
    """Classify raw input as 'coordinates', 'postal_code' or 'place'."""
    q = query.strip()
    if parse_coordinates(q) is not None:
        return "coordinates"
    if any(p.match(q) for p in _POSTAL_RES):
        return "postal_code"
    return "place"


def parse_coordinates(query: str) -> tuple[float, float] | None:
    m = _COORD_RE.match(query)
    if not m:
        return None
    lat, lon = float(m.group(1)), float(m.group(2))
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon


def _similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()


def _split_qualifier(query: str) -> tuple[str, str | None]:
    """'Paris, Texas' -> ('Paris', 'texas'). The qualifier helps pick the right Paris."""
    parts = [p.strip() for p in query.split(",") if p.strip()]
    if len(parts) <= 1:
        return query.strip(), None
    return parts[0], " ".join(parts[1:]).lower()


def _from_open_meteo(r: dict) -> Location:
    bits = [r.get("name"), r.get("admin1"), r.get("country")]
    return Location(
        name=r["name"],
        display_name=", ".join(dict.fromkeys(b for b in bits if b)),
        latitude=r["latitude"],
        longitude=r["longitude"],
        country=r.get("country"),
        country_code=r.get("country_code"),
        admin1=r.get("admin1"),
        timezone=r.get("timezone"),
        source="open-meteo",
    )


def _from_nominatim(r: dict) -> Location:
    addr = r.get("address") or {}
    name = (
        r.get("name")
        or addr.get("city")
        or addr.get("town")
        or addr.get("village")
        or addr.get("postcode")
        or r.get("display_name", "").split(",")[0]
    )
    return Location(
        name=name,
        display_name=r.get("display_name", name),
        latitude=float(r["lat"]),
        longitude=float(r["lon"]),
        country=addr.get("country"),
        country_code=(addr.get("country_code") or "").upper() or None,
        admin1=addr.get("state"),
        source="nominatim",
    )


def _rank_open_meteo(results: list[dict], name: str, qualifier: str | None) -> list[tuple[float, dict]]:
    scored = []
    for r in results:
        score = 2.0 * _similarity(r.get("name", ""), name)
        if qualifier:
            haystack = " ".join(str(r.get(k, "")) for k in ("country", "country_code", "admin1", "admin2")).lower()
            if any(tok in haystack for tok in qualifier.split()):
                score += 1.5
        # Bigger places are more likely what people mean (log scale, max ~ +1).
        score += math.log10((r.get("population") or 0) + 1) / 7
        scored.append((score, r))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored


def _is_ambiguous(ranked: list[tuple[float, dict]], qualifier: str | None) -> bool:
    """Several similarly named, similarly sized places, and the user didn't say which."""
    if qualifier or len(ranked) < 2:
        return False
    (_, a), (_, b) = ranked[0], ranked[1]
    if _similarity(a["name"], b["name"]) < 0.9:
        return False
    pa, pb = a.get("population") or 0, b.get("population") or 0
    return pa == 0 or pb >= 0.2 * pa


async def _search_open_meteo(name: str) -> list[dict]:
    data = await get_json(OPEN_METEO_GEOCODE, {"name": name, "count": 10, "language": "en", "format": "json"}, service="Open-Meteo geocoding")
    return data.get("results") or []


async def _search_nominatim(query: str, limit: int = 5) -> list[dict]:
    data = await get_json(
        NOMINATIM_SEARCH,
        {"q": query, "format": "jsonv2", "limit": limit, "addressdetails": 1, "accept-language": "en"},
        service="Nominatim geocoding",
    )
    return data if isinstance(data, list) else []


async def reverse_geocode(lat: float, lon: float) -> Location:
    """Name for a coordinate pair. Never fails: falls back to the raw numbers."""
    fallback = Location(name=f"{lat:.4f}, {lon:.4f}", display_name=f"{lat:.4f}, {lon:.4f}", latitude=lat, longitude=lon, source="coordinates")
    try:
        r = await get_json(NOMINATIM_REVERSE, {"lat": lat, "lon": lon, "format": "jsonv2", "zoom": 10, "addressdetails": 1, "accept-language": "en"}, service="Nominatim reverse geocoding")
    except UpstreamError:
        return fallback
    if not isinstance(r, dict) or "lat" not in r:
        return fallback
    loc = _from_nominatim(r)
    # Keep the user's exact point; the reverse lookup only supplies the name.
    loc.latitude, loc.longitude, loc.source = lat, lon, "coordinates"
    return loc


def _dedupe(locs: list[Location]) -> list[Location]:
    seen, out = set(), []
    for loc in locs:
        key = (round(loc.latitude, 2), round(loc.longitude, 2))
        if key not in seen:
            seen.add(key)
            out.append(loc)
    return out


async def geocode(query: str) -> GeocodeResult:
    q = (query or "").strip()
    if not q:
        raise LocationNotFoundError("Please enter a location: a city, postal code, landmark or 'lat, lon'.")
    if len(q) > 200:
        raise LocationNotFoundError("That location is too long. Please shorten it.")

    cache_key = q.lower()
    hit = _CACHE.get(cache_key)
    if hit and time.time() - hit[0] < _CACHE_TTL:
        return hit[1]

    result = await _geocode_uncached(q)
    _CACHE[cache_key] = (time.time(), result)
    return result


FUZZY_BUDGET_SECONDS = 6.0  # stop trying typo variants after this, so "not found" stays fast


async def _geocode_uncached(q: str) -> GeocodeResult:
    started = time.monotonic()
    kind = detect_input_type(q)

    # 1. Coordinates
    if kind == "coordinates":
        lat, lon = parse_coordinates(q)  # type: ignore[misc]
        return GeocodeResult(query=q, input_type="coordinates", best=await reverse_geocode(lat, lon))

    # 2. Postal codes
    if kind == "postal_code":
        hits = await _search_nominatim(q)
        if hits:
            locs = _dedupe([_from_nominatim(h) for h in hits])
            # The same ZIP can exist in several countries (e.g. 10001 in the US and France).
            countries = {loc.country_code for loc in locs}
            return GeocodeResult(query=q, input_type="postal_code", best=locs[0], alternatives=locs[1:5], ambiguous=len(countries) > 1)
        # Some numeric inputs are really names; fall through to a place search.

    # 3. Places: Open-Meteo first
    name, qualifier = _split_qualifier(q)
    raw = await _search_open_meteo(name)
    fuzzy = False
    if len(name) >= 5 and not any(r.get("name", "").lower() == name.lower() for r in raw):
        # No exact name match, so the user may have made a typo ("Pariss"). Also
        # search a shorter prefix and let similarity + population pick the winner.
        seen = {r.get("id") for r in raw}
        extra = [r for r in await _search_open_meteo(name[:-1]) if r.get("id") not in seen]
        if extra:
            raw += extra
            fuzzy = True
    ranked = _rank_open_meteo(raw, name, qualifier)
    best_is_good = bool(ranked) and _similarity(ranked[0][1]["name"], name) >= 0.75
    if qualifier and ranked and ranked[0][0] < 3.0:
        best_is_good = False  # e.g. "Paris, Japan": no Paris in Japan, so let Nominatim try

    if best_is_good:
        locs = _dedupe([_from_open_meteo(r) for _, r in ranked])
        is_fuzzy = fuzzy and ranked[0][1].get("name", "").lower() != name.lower()
        return GeocodeResult(query=q, input_type="city", best=locs[0], alternatives=locs[1:5], ambiguous=_is_ambiguous(ranked, qualifier) or is_fuzzy, fuzzy=is_fuzzy)

    # 4. Landmarks, addresses, anything OSM knows
    hits = await _search_nominatim(q)
    if hits:
        locs = _dedupe([_from_nominatim(h) for h in hits])
        top = hits[0]
        is_settlement = top.get("category") == "place" or top.get("addresstype") in {"city", "town", "village", "hamlet", "municipality"}
        return GeocodeResult(query=q, input_type="city" if is_settlement else "landmark", best=locs[0], alternatives=locs[1:5])

    # 5. Weak Open-Meteo matches are still better than nothing
    if ranked and _similarity(ranked[0][1]["name"], name) >= 0.6:
        locs = _dedupe([_from_open_meteo(r) for _, r in ranked])
        return GeocodeResult(query=q, input_type="city", best=locs[0], alternatives=locs[1:5], fuzzy=True)

    # 6. Fuzzy fallback for typos: try shorter prefixes ("Londn" -> "Lond" -> London)
    # (cut=1 was already searched above for names of 5+ characters)
    for cut in range(2 if len(name) >= 5 else 1, 4):
        prefix = name[:-cut]
        if len(prefix) < 3 or time.monotonic() - started > FUZZY_BUDGET_SECONDS:
            break
        candidates = await _search_open_meteo(prefix)
        good = [r for r in candidates if _similarity(r.get("name", ""), name) >= 0.6]
        if good:
            ranked = _rank_open_meteo(good, name, qualifier)
            locs = _dedupe([_from_open_meteo(r) for _, r in ranked])
            return GeocodeResult(query=q, input_type="city", best=locs[0], alternatives=locs[1:5], fuzzy=True, ambiguous=True)

    raise LocationNotFoundError(
        f"We couldn't find a place called '{q}'. Check the spelling, add a country (e.g. 'Paris, France'), or try a postal code or 'lat, lon'.",
        details={"query": q},
    )


def clear_cache() -> None:
    _CACHE.clear()
