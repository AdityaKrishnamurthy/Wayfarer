import os
from datetime import datetime
from typing import List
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
from .base import ActivitiesProvider


class OpenTripMapAdapter(ActivitiesProvider):
    def __init__(self):
        self.api_key = os.getenv("ACTIVITIES_API_KEY")
        self.provider_name = os.getenv("ACTIVITIES_PROVIDER", "opentripmap")

    def is_configured(self) -> bool:
        return bool(self.api_key and len(self.api_key) > 5)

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
                agent_name="Local explorer",
                status=AgentStatus.SKIPPED,
                data=[],
                warnings=["Activities API key not configured; live discovery unavailable."],
                error=APIError(
                    code=ErrorCode.PROVIDER_ERROR,
                    message="Activities API key not configured"
                ),
                duration_ms=5,
            )

        # In production: query OpenTripMap places API by geoname and radius
        return AgentResultEnvelope[List[ActivityOption]](
            agent_name="Local explorer",
            status=AgentStatus.PARTIAL,
            data=[],
            warnings=["Live activities provider query skipped pending active quota."],
            duration_ms=int((datetime.utcnow() - start_time).total_seconds() * 1000),
        )
