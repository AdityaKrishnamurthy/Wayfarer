import os
import re
from datetime import date, datetime
from typing import Optional, List, Dict, Any
from urllib.parse import quote
import httpx
from ...schemas import (
    FlightOption,
    FlightSegment,
    Currency,
    Freshness,
    ProviderSource,
    AgentResultEnvelope,
    AgentStatus,
    APIError,
    ErrorCode,
)
from ..http import request_with_retry, elapsed_ms
from .base import FlightProvider
from ...schemas.common import utc_now

AGENT_NAME = "Flight researcher"
MAX_OPTIONS = 10
ISO_DURATION = re.compile(r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?)?$")


def parse_iso_duration(value: Optional[str]) -> int:
    """Parse an ISO 8601 duration such as PT02H26M or P1DT2H into minutes."""
    match = ISO_DURATION.match(value or "")
    if not match:
        return 0
    days, hours, minutes = (int(g) if g else 0 for g in match.groups())
    return days * 1440 + hours * 60 + minutes


class DuffelFlightAdapter(FlightProvider):
    def __init__(self, transport: Optional[httpx.AsyncBaseTransport] = None):
        self.access_token = os.getenv("DUFFEL_ACCESS_TOKEN")
        self.base_url = "https://api.duffel.com"
        self._transport = transport

    def is_configured(self) -> bool:
        return bool(self.access_token and self.access_token.startswith("duffel_"))

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            base_url=self.base_url,
            timeout=20.0,
            transport=self._transport,
            headers={
                "Authorization": f"Bearer {self.access_token}",
                "Duffel-Version": "v2",
                "Accept": "application/json",
                "Accept-Encoding": "gzip",
                "Content-Type": "application/json",
            },
        )

    def _failure(self, start, message: str, warning: str) -> AgentResultEnvelope[List[FlightOption]]:
        return AgentResultEnvelope[List[FlightOption]](
            agent_name=AGENT_NAME,
            status=AgentStatus.FAILED,
            data=[],
            warnings=[warning],
            error=APIError(code=ErrorCode.PROVIDER_ERROR, message=message),
            duration_ms=elapsed_ms(start),
        )

    async def _resolve_iata(self, client: httpx.AsyncClient, place: str) -> Optional[str]:
        """Resolve free text like 'London, UK' to an IATA city or airport code."""
        cleaned = place.strip()
        if re.fullmatch(r"[A-Za-z]{3}", cleaned):
            return cleaned.upper()
        query = cleaned.split(",")[0].strip()
        res = await request_with_retry(client, "GET", "/places/suggestions", params={"query": query})
        if res.status_code != 200:
            return None
        suggestions = res.json().get("data") or []
        for kind in ("city", "airport"):
            for item in suggestions:
                if item.get("type") == kind and item.get("iata_code"):
                    return item["iata_code"]
        return None

    def _normalize(self, offer: Dict[str, Any], live_mode: bool, verify_url: Optional[str]) -> Optional[FlightOption]:
        try:
            first_slice = offer["slices"][0]
            segments = first_slice["segments"]
            first_seg, last_seg = segments[0], segments[-1]
            carrier = first_seg.get("marketing_carrier") or {}
            normalized_segments = [
                FlightSegment(
                    departure_airport=seg["origin"]["iata_code"],
                    arrival_airport=seg["destination"]["iata_code"],
                    departure_time=datetime.fromisoformat(seg["departing_at"]),
                    arrival_time=datetime.fromisoformat(seg["arriving_at"]),
                    carrier=(seg.get("marketing_carrier") or {}).get("name", "Unknown"),
                    flight_number=f"{(seg.get('marketing_carrier') or {}).get('iata_code', '')}{seg.get('marketing_carrier_flight_number', '')}",
                    duration_minutes=parse_iso_duration(seg.get("duration")),
                )
                for seg in segments
            ]
            return FlightOption(
                id=f"duf_{offer['id']}",
                airline=(offer.get("owner") or {}).get("name") or carrier.get("name", "Unknown"),
                flight_number=f"{carrier.get('iata_code', '')}{first_seg.get('marketing_carrier_flight_number', '')}",
                departure_airport=first_seg["origin"]["iata_code"],
                arrival_airport=last_seg["destination"]["iata_code"],
                departure_time=datetime.fromisoformat(first_seg["departing_at"]),
                arrival_time=datetime.fromisoformat(last_seg["arriving_at"]),
                duration_minutes=parse_iso_duration(first_slice.get("duration")),
                stops=len(segments) - 1,
                price=float(offer["total_amount"]),
                currency=Currency(offer["total_currency"]),
                cabin_class="economy",
                segments=normalized_segments,
                source=ProviderSource(
                    provider="Duffel" if live_mode else "Duffel (test mode)",
                    external_id=offer["id"],
                    url=verify_url if live_mode else None,
                    retrieved_at=utc_now(),
                    freshness=Freshness.LIVE if live_mode else Freshness.DEMO,
                ),
            )
        except (KeyError, IndexError, TypeError, ValueError):
            # Malformed or unsupported provider item: skip rather than invent fields
            return None

    async def search_flights(
        self,
        origin: str,
        destination: str,
        departure_date: date,
        return_date: Optional[date],
        travellers: int = 1,
        currency: Currency = Currency.USD,
    ) -> AgentResultEnvelope[List[FlightOption]]:
        start_time = utc_now()
        if not self.is_configured():
            return AgentResultEnvelope[List[FlightOption]](
                agent_name=AGENT_NAME,
                status=AgentStatus.SKIPPED,
                data=[],
                warnings=["Duffel access token not configured; live flight search unavailable."],
                error=APIError(code=ErrorCode.PROVIDER_ERROR, message="Duffel access token not set on server"),
                duration_ms=5,
            )

        try:
            async with self._client() as client:
                origin_code = await self._resolve_iata(client, origin)
                destination_code = await self._resolve_iata(client, destination)
                if not origin_code or not destination_code:
                    unresolved = origin if not origin_code else destination
                    return self._failure(
                        start_time,
                        f"Could not resolve an airport for '{unresolved}'",
                        f"Duffel could not match '{unresolved}' to an airport or city code.",
                    )

                slices = [{"origin": origin_code, "destination": destination_code, "departure_date": departure_date.isoformat()}]
                if return_date:
                    slices.append({"origin": destination_code, "destination": origin_code, "departure_date": return_date.isoformat()})
                body = {
                    "data": {
                        "slices": slices,
                        "passengers": [{"type": "adult"} for _ in range(max(1, travellers))],
                        "cabin_class": "economy",
                    }
                }
                res = await request_with_retry(
                    client,
                    "POST",
                    "/air/offer_requests",
                    params={"return_offers": "true", "supplier_timeout": 15000},
                    json=body,
                )
        except httpx.HTTPError as exc:
            return self._failure(start_time, f"Duffel request failed: {type(exc).__name__}", "Duffel request failed or timed out.")

        if res.status_code not in (200, 201):
            try:
                detail = (res.json().get("errors") or [{}])[0].get("message", "")
            except ValueError:
                detail = ""
            return self._failure(
                start_time,
                f"Duffel returned HTTP {res.status_code}: {detail}"[:200],
                f"Duffel returned error {res.status_code}.",
            )

        payload = res.json().get("data") or {}
        live_mode = bool(payload.get("live_mode"))
        verify_query = f"Flights from {origin_code} to {destination_code} on {departure_date.isoformat()}"
        if return_date:
            verify_query += f" returning {return_date.isoformat()}"
        verify_url = f"https://www.google.com/travel/flights?q={quote(verify_query)}"

        normalized: List[FlightOption] = []
        skipped_currency = set()
        for offer in payload.get("offers") or []:
            offer_currency = offer.get("total_currency") if isinstance(offer, dict) else None
            if offer_currency and offer_currency != currency.value:
                skipped_currency.add(str(offer_currency))
                continue
            option = self._normalize(offer, live_mode, verify_url)
            if option is not None:
                normalized.append(option)

        normalized.sort(key=lambda o: o.price)
        normalized = normalized[:MAX_OPTIONS]

        warnings: List[str] = []
        if not live_mode:
            warnings.append("Duffel test mode: offers come from the sandbox airline 'Duffel Airways' and are not real fares.")
        if skipped_currency:
            warnings.append(
                f"Duffel priced offers in {', '.join(sorted(skipped_currency))}, not {currency.value}; "
                "currency conversion is not supported, so those offers were excluded."
            )

        source = ProviderSource(
            provider="Duffel" if live_mode else "Duffel (test mode)",
            external_id=payload.get("id"),
            retrieved_at=utc_now(),
            freshness=Freshness.LIVE if live_mode else Freshness.DEMO,
        )
        return AgentResultEnvelope[List[FlightOption]](
            agent_name=AGENT_NAME,
            status=AgentStatus.SUCCESS if normalized else AgentStatus.PARTIAL,
            data=normalized,
            sources=[source],
            warnings=warnings or ([] if normalized else ["Duffel returned no usable offers for this route and date."]),
            duration_ms=elapsed_ms(start_time),
        )
