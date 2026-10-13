from abc import ABC, abstractmethod
from datetime import date
from typing import Optional, List
from ...schemas import FlightOption, Currency, AgentResultEnvelope


class FlightProvider(ABC):
    @abstractmethod
    async def search_flights(
        self,
        origin: str,
        destination: str,
        departure_date: date,
        return_date: Optional[date],
        travellers: int = 1,
        currency: Currency = Currency.USD,
    ) -> AgentResultEnvelope[List[FlightOption]]:
        """Search flights and return normalized FlightOption results envelope."""
        pass
