from typing import List, Optional
from ...schemas import (
    TripBrief,
    HotelOption,
    AgentResultEnvelope,
    AgentStatus,
)
from .base import HotelProvider
from .demo import DemoHotelAdapter
from .hotelbeds import HotelbedsHotelAdapter


class HotelAgent:
    def __init__(self, provider: Optional[HotelProvider] = None):
        if provider:
            self.provider = provider
        else:
            hotelbeds = HotelbedsHotelAdapter()
            self.provider = hotelbeds if hotelbeds.is_configured() else DemoHotelAdapter()

    async def execute(self, brief: TripBrief) -> AgentResultEnvelope[List[HotelOption]]:
        envelope = await self.provider.search_hotels(
            destination=brief.destination,
            check_in=brief.start_date,
            check_out=brief.end_date,
            guests=brief.travellers_count,
            currency=brief.currency,
        )

        if envelope.status != AgentStatus.SUCCESS or not envelope.data:
            return envelope

        options = envelope.data
        nights = max(1, (brief.end_date - brief.start_date).days)

        # Budget allowance heuristic for stay: 35-50% of total budget
        target_hotel_budget = brief.budget * 0.45 if brief.budget > 0 else 10000.0

        def score_hotel(hotel: HotelOption) -> float:
            score = 0.0
            # Higher rating is better (up to 40 pts)
            if hotel.rating:
                score += (hotel.rating / 5.0) * 40

            # Fits within total hotel budget allocation (up to 40 pts)
            if target_hotel_budget > 0:
                cost_ratio = hotel.total_price / target_hotel_budget
                score += max(0, (1.0 - cost_ratio) * 40)

            # Amenities matching interests/preferences
            for pref in brief.soft_preferences + brief.hard_constraints:
                for amenity in hotel.amenities:
                    if pref.lower() in amenity.lower():
                        score += 10
            return score

        sorted_options = sorted(options, key=score_hotel, reverse=True)

        return AgentResultEnvelope[List[HotelOption]](
            agent_name="Stay researcher",
            status=AgentStatus.SUCCESS,
            data=sorted_options,
            sources=envelope.sources,
            warnings=envelope.warnings,
            duration_ms=envelope.duration_ms,
        )
