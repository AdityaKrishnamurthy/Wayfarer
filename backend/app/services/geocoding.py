from typing import Dict, Optional, Tuple
import httpx
from ..adapters.http import request_with_retry

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
# Nominatim's usage policy requires an identifying User-Agent and low request volume.
USER_AGENT = "Wayfarer/0.1 (travel planning research; server-side geocoding)"

_cache: Dict[str, Tuple[float, float]] = {}


async def geocode(place: str, transport: Optional[httpx.AsyncBaseTransport] = None) -> Optional[Tuple[float, float]]:
    """Resolve a place name to (latitude, longitude) via OpenStreetMap Nominatim. Cached in-process."""
    key = place.strip().lower()
    if not key:
        return None
    if key in _cache:
        return _cache[key]

    try:
        async with httpx.AsyncClient(timeout=10.0, transport=transport, headers={"User-Agent": USER_AGENT}) as client:
            res = await request_with_retry(client, "GET", NOMINATIM_URL, params={"q": place, "format": "jsonv2", "limit": 1})
    except httpx.HTTPError:
        return None
    if res.status_code != 200:
        return None

    try:
        results = res.json()
        coords = (float(results[0]["lat"]), float(results[0]["lon"]))
    except (ValueError, KeyError, IndexError, TypeError):
        return None
    _cache[key] = coords
    return coords
