import os
from datetime import date, datetime
from typing import Optional, List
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
from .base import FlightProvider


class AmadeusFlightAdapter(FlightProvider):
    def __init__(self):
        self.client_id = os.getenv("AMADEUS_CLIENT_ID")
        self.client_secret = os.getenv("AMADEUS_CLIENT_SECRET")
        self.base_url = "https://test.api.amadeus.com"
        self._token: Optional[str] = None
        self._token_expires_at: Optional[datetime] = None

    def is_configured(self) -> bool:
        return bool(self.client_id and self.client_secret)

    async def _authenticate(self) -> Optional[str]:
        if not self.is_configured():
            return None
        if self._token and self._token_expires_at and datetime.utcnow() < self._token_expires_at:
            return self._token

        auth_url = f"{self.base_url}/v1/security/oauth2/token"
        data = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
        }
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(auth_url, data=data)
                if res.status_code == 200:
                    payload = res.json()
                    self._token = payload.get("access_token")
                    expires_in = payload.get("expires_in", 1799)
                    self._token_expires_at = datetime.utcnow()
                    return self._token
        except Exception:
            return None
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
        start_time = datetime.utcnow()
        if not self.is_configured():
            return AgentResultEnvelope[List[FlightOption]](
                agent_name="Flight researcher",
                status=AgentStatus.SKIPPED,
                data=[],
                warnings=["Amadeus credentials not configured; live flight search unavailable."],
                error=APIError(
                    code=ErrorCode.PROVIDER_ERROR,
                    message="Amadeus API credentials not set on server"
                ),
                duration_ms=5,
            )

        token = await self._authenticate()
        if not token:
            return AgentResultEnvelope[List[FlightOption]](
                agent_name="Flight researcher",
                status=AgentStatus.FAILED,
                data=[],
                warnings=["Amadeus OAuth authentication failed."],
                error=APIError(
                    code=ErrorCode.PROVIDER_ERROR,
                    message="Failed to obtain Amadeus access token"
                ),
                duration_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
            )

        # In production, query Amadeus /v2/shopping/flight-offers
        # If API returns results, normalize into FlightOption with Freshness.LIVE
        headers = {"Authorization": f"Bearer {token}"}
        params = {
            "originLocationCode": origin[:3].upper(),
            "destinationLocationCode": destination[:3].upper(),
            "departureDate": departure_date.isoformat(),
            "adults": travellers,
            "currencyCode": currency.value,
            "max": 5,
        }
        if return_date:
            params["returnDate"] = return_date.isoformat()

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                res = await client.get(
                    f"{self.base_url}/v2/shopping/flight-offers",
                    headers=headers,
                    params=params,
                )
                if res.status_code != 200:
                    return AgentResultEnvelope[List[FlightOption]](
                        agent_name="Flight researcher",
                        status=AgentStatus.FAILED,
                        data=[],
                        warnings=[f"Amadeus returned error {res.status_code}"],
                        error=APIError(
                            code=ErrorCode.PROVIDER_ERROR,
                            message=f"Amadeus query failed: {res.text[:200]}"
                        ),
                        duration_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
                    )

                raw_data = res.json().get("data", [])
                normalized: List[FlightOption] = []
                for item in raw_data:
                    itineraries = item.get("itineraries", [])
                    if not itineraries:
                        continue
                    first_itin = itineraries[0]
                    first_seg = first_itin["segments"][0]
                    last_seg = first_itin["segments"][-1]

                    price_total = float(item["price"]["total"])
                    currency_code = Currency(item["price"].get("currency", currency.value))

                    source = ProviderSource(
                        provider="Amadeus Self-Service",
                        external_id=str(item.get("id")),
                        url="https://test.api.amadeus.com/v2/shopping/flight-offers",
                        retrieved_at=datetime.utcnow(),
                        freshness=Freshness.LIVE,
                    )

                    normalized.append(
                        FlightOption(
                            id=f"am_{item.get('id')}",
                            airline=first_seg.get("carrierCode", "Unknown"),
                            flight_number=f"{first_seg.get('carrierCode')}{first_seg.get('number')}",
                            departure_airport=first_seg["departure"]["iataCode"],
                            arrival_airport=last_seg["arrival"]["iataCode"],
                            departure_time=datetime.fromisoformat(first_seg["departure"]["at"]),
                            arrival_time=datetime.fromisoformat(last_seg["arrival"]["at"]),
                            duration_minutes=int(first_itin.get("duration", "PT0M").replace("PT", "").replace("H", "*60+").replace("M", "") or 0),
                            stops=len(first_itin["segments"]) - 1,
                            price=price_total,
                            currency=currency_code,
                            cabin_class="economy",
                            source=source,
                        )
                    )

                return AgentResultEnvelope[List[FlightOption]](
                    agent_name="Flight researcher",
                    status=AgentStatus.SUCCESS,
                    data=normalized,
                    duration_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
                )
        except Exception as e:
            return AgentResultEnvelope[List[FlightOption]](
                agent_name="Flight researcher",
                status=AgentStatus.FAILED,
                data=[],
                warnings=[f"Amadeus request exception: {str(e)}"],
                error=APIError(code=ErrorCode.PROVIDER_ERROR, message=str(e)),
                duration_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
            )
