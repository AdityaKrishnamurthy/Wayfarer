import json
import logging
import os
import sqlite3
from collections import Counter
from collections.abc import Awaitable, Callable
from hashlib import sha256
from threading import Lock
from typing import TypeVar

from pydantic import ValidationError

from ..db import get_trip_repository
from ..schemas import ActivityOption, AgentResultEnvelope, AgentStatus, FlightOption, Freshness, HotelOption


PROVIDER_TTLS = {
    "serpapi_flights": ("FLIGHT_CACHE_TTL_SECONDS", 900),
    "serpapi_hotels": ("HOTEL_CACHE_TTL_SECONDS", 3600),
    "duffel": ("FLIGHT_CACHE_TTL_SECONDS", 900),
    "hotelbeds": ("HOTEL_CACHE_TTL_SECONDS", 3600),
    "opentripmap": ("ACTIVITY_CACHE_TTL_SECONDS", 86400),
}


def provider_ttl(provider: str) -> int:
    variable, default = PROVIDER_TTLS[provider]
    try:
        return max(0, int(os.getenv(variable, str(default))))
    except ValueError:
        return default


def request_hash(**parameters) -> str:
    def normalize(value):
        if isinstance(value, str):
            return " ".join(value.split()).casefold()
        if isinstance(value, list):
            return [normalize(item) for item in value]
        return value

    canonical = {name: normalize(value) for name, value in parameters.items()}
    return sha256(json.dumps(canonical, default=str, sort_keys=True).encode("utf-8")).hexdigest()

logger = logging.getLogger(__name__)
Option = TypeVar("Option", ActivityOption, FlightOption, HotelOption)
_cache_lookups: Counter[str] = Counter()
_stats_lock = Lock()


def _record_lookup(result: str) -> None:
    with _stats_lock:
        _cache_lookups[result] += 1


def provider_cache_stats() -> dict:
    with _stats_lock:
        hits = _cache_lookups["hits"]
        misses = _cache_lookups["misses"]
    return {
        "hits": hits,
        "misses": misses,
        "hit_rate": hits / (hits + misses) if hits + misses else 0.0,
        "quota_calls_saved": hits,
    }


async def cached_provider_search(
    provider: str,
    mode: str,
    option: type[Option],
    search: Callable[[], Awaitable[AgentResultEnvelope[list[Option]]]],
    parameters: dict,
    *,
    force_refresh: bool = False,
) -> AgentResultEnvelope[list[Option]]:
    ttl = provider_ttl(provider)
    if ttl == 0:
        return await search()

    key = request_hash(mode=mode, **parameters)
    if not force_refresh:
        try:
            raw = get_trip_repository().get_provider_response(provider, key, ttl)
            if raw is not None:
                envelope = AgentResultEnvelope[list[option]].model_validate_json(raw)
                for source in [*envelope.sources, *(item.source for item in envelope.data or [])]:
                    if source.freshness != Freshness.DEMO:
                        source.freshness = Freshness.CACHED
                envelope.duration_ms = 0
                _record_lookup("hits")
                return envelope
        except (sqlite3.Error, ValidationError):
            logger.warning("Could not read cached %s results", provider)
        _record_lookup("misses")

    envelope = await search()
    if envelope.status == AgentStatus.SUCCESS:
        try:
            get_trip_repository().save_provider_response(provider, key, envelope.model_dump_json(), ttl)
        except sqlite3.Error:
            logger.warning("Could not cache %s results", provider)
    return envelope
