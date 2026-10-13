from abc import ABC, abstractmethod
from datetime import date
from typing import Optional, List
from ...schemas import HotelOption, Currency, AgentResultEnvelope


class HotelProvider(ABC):
    @abstractmethod
    async def search_hotels(
        self,
        destination: str,
        check_in: date,
        check_out: date,
        guests: int = 1,
        currency: Currency = Currency.USD,
    ) -> AgentResultEnvelope[List[HotelOption]]:
        """Search hotels and return normalized HotelOption results envelope."""
        pass
