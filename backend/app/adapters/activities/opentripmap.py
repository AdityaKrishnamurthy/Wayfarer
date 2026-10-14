import os
import re
from datetime import datetime
from typing import List, Optional, Dict, Any
import httpx
from ...schemas import (
    ActivityOption,
    Currency,
    Freshness,
    ProviderSource,
    AgentResultEnvelope,
    AgentStatus,
    TravelPace,
    APIError,
    ErrorCode,
)
from ..http import request_with_retry, elapsed_ms
from .base import ActivitiesProvider

AGENT_NAME = "Local explorer"
SEARCH_RADIUS_M = 10000
MAX_PLACES = {TravelPace.RELAXED: 15, TravelPace.BALANCED: 25, TravelPace.FAST: 35}

# Map traveller interests onto OpenTripMap "kinds" categories
INTEREST_KINDS = {
    "food": "foods", "culinary": "foods", "cuisine": "foods", "dining": "foods",
    "history": "historic", "heritage": "historic", "historic": "historic",
    "museum": "museums", "museums": "museums", "art": "museums",
    "nature": "natural", "gardens": "gardens_and_parks", "parks": "gardens_and_parks", "hiking": "natural",
    "temples": "religion", "religion": "religion", "shrines": "religion",
    "architecture": "architecture", "culture": "cultural",
    "beach": "beaches", "beaches": "beaches",
}
KIND_CATEGORIES = [
    ("foods", "culinary"), ("museums", "museum"), ("religion", "culture"), ("historic", "history"),
    ("architecture", "architecture"), ("natural", "nature"), ("gardens_and_parks", "nature"),
    ("beaches", "nature"), ("cultural", "culture"),
]


class OpenTripMapAdapter(ActivitiesProvider):
    def __init__(self, transport: Optional[httpx.AsyncBaseTransport] = None):
        self.api_key = os.getenv("ACTIVITIES_API_KEY")
        self.provider_name = os.getenv("ACTIVITIES_PROVIDER", "opentripmap")
        self.base_url = "https://api.opentripmap.com/0.1/en/places"
        self._transport = transport

    def is_configured(self) -> bool:
        return bool(self.api_key and len(self.api_key) > 5)

    def _failure(self, start, message: str, warning: str) -> AgentResultEnvelope[List[ActivityOption]]:
        return AgentResultEnvelope[List[ActivityOption]](
            agent_name=AGENT_NAME,
            status=AgentStatus.FAILED,
            data=[],
            warnings=[warning],
            error=APIError(code=ErrorCode.PROVIDER_ERROR, message=message),
            duration_ms=elapsed_ms(start),
        )

    @staticmethod
    def _kinds_for(interests: List[str]) -> str:
        kinds = []
        for interest in interests:
            for word in re.findall(r"[a-z]+", interest.lower()):
                kind = INTEREST_KINDS.get(word)
                if kind and kind not in kinds:
                    kinds.append(kind)
        return ",".join(kinds) or "interesting_places"

    @staticmethod
    def _source_url(place: Dict[str, Any]) -> Optional[str]:
        osm = place.get("osm") or ""
        if re.fullmatch(r"(node|way|relation)/\d+", osm):
            return f"https://www.openstreetmap.org/{osm}"
        wikidata = place.get("wikidata") or ""
        if re.fullmatch(r"Q\d+", wikidata):
            return f"https://www.wikidata.org/wiki/{wikidata}"
        return None

    def _normalize(self, place: Dict[str, Any], city: str, currency: Currency) -> Optional[ActivityOption]:
        name = (place.get("name") or "").strip()
        xid = place.get("xid")
        if not name or not xid:
            return None
        kinds = [k for k in (place.get("kinds") or "").split(",") if k]
        category = next((label for kind, label in KIND_CATEGORIES if kind in kinds), "sightseeing")
        readable = ", ".join(k.replace("_", " ") for k in kinds[:4])
        return ActivityOption(
            id=f"otm_{xid}",
            title=name,
            description=f"Listed by OpenTripMap as: {readable}." if readable else "Listed by OpenTripMap.",
            location=city,
            category=category,
            estimated_duration_minutes=90,
            cost=0.0,
            cost_known=False,
            currency=currency,
            booking_required=False,
            source=ProviderSource(
                provider="OpenTripMap",
                external_id=xid,
                url=self._source_url(place),
                retrieved_at=datetime.utcnow(),
                freshness=Freshness.LIVE,
            ),
            tags=[k.replace("_", " ") for k in kinds[:5]],
        )

    async def search_activities(
        self,
        destination: str,
        interests: List[str],
        pace: TravelPace = TravelPace.BALANCED,
        currency: Currency = Currency.USD,
    ) -> AgentResultEnvelope[List[ActivityOption]]:
        start_time = datetime.utcnow()
        if not self.is_configured():
            return AgentResultEnvelope[List[ActivityOption]](
                agent_name=AGENT_NAME,
                status=AgentStatus.SKIPPED,
                data=[],
                warnings=["Activities API key not configured; live discovery unavailable."],
                error=APIError(
                    code=ErrorCode.PROVIDER_ERROR,
                    message="Activities API key not configured"
                ),
                duration_ms=5,
            )

        city = destination.split(",")[0].strip()
        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=15.0, transport=self._transport) as client:
                geo = await request_with_retry(client, "GET", "/geoname", params={"name": city, "apikey": self.api_key})
                if geo.status_code != 200:
                    return self._failure(start_time, f"OpenTripMap geoname returned HTTP {geo.status_code}", f"OpenTripMap returned error {geo.status_code}.")
                geo_data = geo.json()
                if geo_data.get("status") != "OK" or "lat" not in geo_data or "lon" not in geo_data:
                    return self._failure(start_time, f"OpenTripMap could not locate '{city}'", f"OpenTripMap could not locate '{city}'.")

                res = await request_with_retry(
                    client,
                    "GET",
                    "/radius",
                    params={
                        "radius": SEARCH_RADIUS_M,
                        "lat": geo_data["lat"],
                        "lon": geo_data["lon"],
                        "kinds": self._kinds_for(interests),
                        "rate": 2,
                        "format": "json",
                        "limit": MAX_PLACES.get(pace, 25) * 2,
                        "apikey": self.api_key,
                    },
                )
                if res.status_code != 200:
                    return self._failure(start_time, f"OpenTripMap radius returned HTTP {res.status_code}", f"OpenTripMap returned error {res.status_code}.")
                places = res.json()
        except (httpx.HTTPError, ValueError) as exc:
            return self._failure(start_time, f"OpenTripMap request failed: {type(exc).__name__}", "OpenTripMap request failed or timed out.")

        normalized: List[ActivityOption] = []
        for place in places if isinstance(places, list) else []:
            option = self._normalize(place, city, currency) if isinstance(place, dict) else None
            if option:
                normalized.append(option)
        normalized = normalized[: MAX_PLACES.get(pace, 25)]

        source = ProviderSource(provider="OpenTripMap", retrieved_at=datetime.utcnow(), freshness=Freshness.LIVE)
        return AgentResultEnvelope[List[ActivityOption]](
            agent_name=AGENT_NAME,
            status=AgentStatus.SUCCESS if normalized else AgentStatus.PARTIAL,
            data=normalized,
            sources=[source],
            warnings=["OpenTripMap does not supply opening hours or admission prices; check before visiting."]
            + ([] if normalized else [f"OpenTripMap found no matching places near {city}."]),
            duration_ms=elapsed_ms(start_time),
        )
