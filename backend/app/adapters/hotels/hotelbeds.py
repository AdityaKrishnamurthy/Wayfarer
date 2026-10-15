import hashlib
import math
import os
import re
import time
from datetime import date, datetime
from typing import Optional, List, Dict, Any
from urllib.parse import quote
import httpx
from ...schemas import (
    HotelOption,
    Currency,
    Freshness,
    ProviderSource,
    AgentResultEnvelope,
    AgentStatus,
    APIError,
    ErrorCode,
)
from ...services.geocoding import geocode
from ..http import request_with_retry, elapsed_ms
from .base import HotelProvider
from ...schemas.common import utc_now

AGENT_NAME = "Stay researcher"
BASE_URLS = {
    "test": "https://api.test.hotelbeds.com",
    "live": "https://api.hotelbeds.com",
}
SEARCH_RADIUS_KM = 15
MAX_HOTELS = 20


def _stars(category_name: Optional[str]) -> Optional[float]:
    match = re.match(r"\s*(\d)", category_name or "")
    if not match:
        return None
    return min(5.0, float(match.group(1)))


class HotelbedsHotelAdapter(HotelProvider):
    def __init__(
        self,
        transport: Optional[httpx.AsyncBaseTransport] = None,
        geocoder_transport: Optional[httpx.AsyncBaseTransport] = None,
    ):
        self.api_key = os.getenv("HOTELBEDS_API_KEY")
        self.secret = os.getenv("HOTELBEDS_SECRET")
        self.environment = (os.getenv("HOTELBEDS_ENV") or "test").lower()
        self._transport = transport
        self._geocoder_transport = geocoder_transport

    def is_configured(self) -> bool:
        return bool(self.api_key and self.secret)

    @property
    def is_live(self) -> bool:
        return self.environment == "live"

    def _signature(self) -> str:
        raw = f"{self.api_key}{self.secret}{int(time.time())}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _failure(self, start, message: str, warning: str) -> AgentResultEnvelope[List[HotelOption]]:
        return AgentResultEnvelope[List[HotelOption]](
            agent_name=AGENT_NAME,
            status=AgentStatus.FAILED,
            data=[],
            warnings=[warning],
            error=APIError(code=ErrorCode.PROVIDER_ERROR, message=message),
            duration_ms=elapsed_ms(start),
        )

    def _cancellation_text(self, rate: Dict[str, Any], currency: str) -> Optional[str]:
        if rate.get("rateClass") == "NRF":
            return "Non-refundable rate"
        policies = rate.get("cancellationPolicies") or []
        if not policies:
            return None
        first = policies[0]
        try:
            deadline = datetime.fromisoformat(first["from"]).strftime("%d %b %Y %H:%M")
            return f"Cancellation fee {currency} {float(first['amount']):.2f} from {deadline}"
        except (KeyError, ValueError, TypeError):
            return None

    def _normalize(self, hotel: Dict[str, Any], nights: int) -> Optional[HotelOption]:
        try:
            currency_code = hotel["currency"]
            rates = [rate for room in hotel.get("rooms") or [] for rate in room.get("rates") or []]
            priced = []
            for rate in rates:
                amount = rate.get("sellingRate") or rate.get("net")
                if amount is not None:
                    priced.append((float(amount), rate))
            if not priced:
                return None
            total, cheapest = min(priced, key=lambda item: item[0])
            board = cheapest.get("boardName")
            name = hotel["name"]
            area = ", ".join(part for part in (hotel.get("zoneName"), hotel.get("destinationName")) if part)
            return HotelOption(
                id=f"hb_{hotel['code']}",
                name=name,
                location=area or "Location not supplied",
                rating=_stars(hotel.get("categoryName")),
                price_per_night=round(total / nights, 2),
                nights=nights,
                total_price=round(total, 2),
                currency=Currency(currency_code),
                amenities=[board.title()] if board else [],
                cancellation_policy=self._cancellation_text(cheapest, currency_code),
                source=ProviderSource(
                    provider="Hotelbeds" if self.is_live else "Hotelbeds (evaluation)",
                    external_id=str(hotel["code"]),
                    url=f"https://www.google.com/maps/search/?api=1&query={quote(f'{name} {area}'.strip())}",
                    retrieved_at=utc_now(),
                    freshness=Freshness.LIVE if self.is_live else Freshness.ESTIMATED,
                ),
            )
        except (KeyError, TypeError, ValueError):
            # Malformed or unsupported provider item: skip rather than invent fields
            return None

    async def search_hotels(
        self,
        destination: str,
        check_in: date,
        check_out: date,
        guests: int = 1,
        currency: Currency = Currency.USD,
    ) -> AgentResultEnvelope[List[HotelOption]]:
        start_time = utc_now()
        if not self.is_configured():
            return AgentResultEnvelope[List[HotelOption]](
                agent_name=AGENT_NAME,
                status=AgentStatus.SKIPPED,
                data=[],
                warnings=["Hotelbeds credentials not configured; live hotel search unavailable."],
                error=APIError(code=ErrorCode.PROVIDER_ERROR, message="Hotelbeds credentials not set on server"),
                duration_ms=5,
            )

        coords = await geocode(destination, transport=self._geocoder_transport)
        if not coords:
            return self._failure(
                start_time,
                f"Could not geocode '{destination}'",
                f"Could not locate '{destination}' on the map, so hotels were not searched.",
            )

        guests = max(1, guests)
        rooms = math.ceil(guests / 2)
        nights = max(1, (check_out - check_in).days)
        body = {
            "stay": {"checkIn": check_in.isoformat(), "checkOut": check_out.isoformat()},
            "occupancies": [{"rooms": rooms, "adults": guests, "children": 0}],
            "geolocation": {"latitude": coords[0], "longitude": coords[1], "radius": SEARCH_RADIUS_KM, "unit": "km"},
            "filter": {"maxHotels": MAX_HOTELS},
        }
        headers = {
            "Api-key": self.api_key,
            "X-Signature": self._signature(),
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
            "Content-Type": "application/json",
        }
        base_url = BASE_URLS["live" if self.is_live else "test"]

        try:
            async with httpx.AsyncClient(timeout=20.0, transport=self._transport) as client:
                res = await request_with_retry(client, "POST", f"{base_url}/hotel-api/1.0/hotels", json=body, headers=headers)
        except httpx.HTTPError as exc:
            return self._failure(start_time, f"Hotelbeds request failed: {type(exc).__name__}", "Hotelbeds request failed or timed out.")

        if res.status_code == 403:
            return self._failure(start_time, "Hotelbeds returned HTTP 403", "Hotelbeds rejected the request (daily evaluation quota of 50 requests may be used up, or the key is invalid).")
        if res.status_code != 200:
            return self._failure(start_time, f"Hotelbeds returned HTTP {res.status_code}", f"Hotelbeds returned error {res.status_code}.")

        try:
            raw_hotels = (res.json().get("hotels") or {}).get("hotels") or []
        except ValueError:
            return self._failure(start_time, "Hotelbeds returned invalid JSON", "Hotelbeds returned an unreadable response.")

        normalized: List[HotelOption] = []
        skipped_currency = set()
        for raw in raw_hotels:
            raw_currency = raw.get("currency") if isinstance(raw, dict) else None
            if raw_currency and raw_currency != currency.value:
                skipped_currency.add(str(raw_currency))
                continue
            option = self._normalize(raw, nights)
            if option is not None:
                normalized.append(option)

        warnings: List[str] = []
        if not self.is_live:
            warnings.append("Hotelbeds evaluation environment: real properties, but rates are indicative and not contracted prices.")
        if skipped_currency:
            warnings.append(
                f"Hotelbeds priced stays in {', '.join(sorted(skipped_currency))}, not {currency.value}; "
                "currency conversion is not supported, so those stays were excluded."
            )
        if not normalized and not skipped_currency:
            warnings.append("Hotelbeds returned no available stays for these dates and area.")

        source = ProviderSource(
            provider="Hotelbeds" if self.is_live else "Hotelbeds (evaluation)",
            retrieved_at=utc_now(),
            freshness=Freshness.LIVE if self.is_live else Freshness.ESTIMATED,
        )
        return AgentResultEnvelope[List[HotelOption]](
            agent_name=AGENT_NAME,
            status=AgentStatus.SUCCESS if normalized else AgentStatus.PARTIAL,
            data=normalized,
            sources=[source],
            warnings=warnings,
            duration_ms=elapsed_ms(start_time),
        )
