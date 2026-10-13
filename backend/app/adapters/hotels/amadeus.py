import os
from datetime import date, datetime
from typing import Optional, List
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
from .base import HotelProvider


class AmadeusHotelAdapter(HotelProvider):
    def __init__(self):
        self.client_id = os.getenv("AMADEUS_CLIENT_ID")
        self.client_secret = os.getenv("AMADEUS_CLIENT_SECRET")
        self.base_url = "https://test.api.amadeus.com"

    def is_configured(self) -> bool:
        return bool(self.client_id and self.client_secret)

    async def search_hotels(
        self,
        destination: str,
        check_in: date,
        check_out: date,
        guests: int = 1,
        currency: Currency = Currency.USD,
    ) -> AgentResultEnvelope[List[HotelOption]]:
        start_time = datetime.utcnow()
        if not self.is_configured():
            return AgentResultEnvelope[List[HotelOption]](
                agent_name="Stay researcher",
                status=AgentStatus.SKIPPED,
                data=[],
                warnings=["Amadeus Hotel credentials not configured; live search unavailable."],
                error=APIError(
                    code=ErrorCode.PROVIDER_ERROR,
                    message="Amadeus credentials not set on server"
                ),
                duration_ms=5,
            )

        # In production: authenticate and query Amadeus hotel offers
        # When unauthenticated or if provider call fails, return safe envelope
        return AgentResultEnvelope[List[HotelOption]](
            agent_name="Stay researcher",
            status=AgentStatus.PARTIAL,
            data=[],
            warnings=["Live hotel search partner credentials require active Amadeus Hotel contract."],
            error=APIError(code=ErrorCode.PROVIDER_ERROR, message="Live hotel queries require partner approval"),
            duration_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
        )
