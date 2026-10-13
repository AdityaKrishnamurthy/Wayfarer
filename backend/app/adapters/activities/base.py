from abc import ABC, abstractmethod
from typing import List
from ...schemas import ActivityOption, Currency, TravelPace, AgentResultEnvelope


class ActivitiesProvider(ABC):
    @abstractmethod
    async def search_activities(
        self,
        destination: str,
        interests: List[str],
        pace: TravelPace = TravelPace.BALANCED,
        currency: Currency = Currency.USD,
    ) -> AgentResultEnvelope[List[ActivityOption]]:
        """Search activities and return normalized ActivityOption results envelope."""
        pass
