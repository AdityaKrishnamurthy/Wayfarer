from functools import partial
from typing import List, Optional
from ...schemas import (
    TripBrief,
    HotelOption,
    AgentResultEnvelope,
    AgentStatus,
)
from ...services.provider_cache import cached_provider_search
from .base import HotelProvider
from .demo import DemoHotelAdapter
from .hotelbeds import HotelbedsHotelAdapter
from .serpapi import SerpApiHotelAdapter


class HotelAgent:
    def __init__(self, provider: Optional[HotelProvider] = None):
        if provider:
            self.provider = provider
        else:
            hotelbeds = HotelbedsHotelAdapter()
            serpapi = SerpApiHotelAdapter()
            self.provider = serpapi if serpapi.is_configured() else (hotelbeds if hotelbeds.is_configured() else DemoHotelAdapter())

    async def execute(self, brief: TripBrief, *, force_refresh: bool = False) -> AgentResultEnvelope[List[HotelOption]]:
        parameters = dict(
            destination=brief.destination,
            check_in=brief.start_date,
            check_out=brief.end_date,
            guests=brief.travellers_count,
            currency=brief.currency,
        )
        search = partial(self.provider.search_hotels, **parameters)
        if isinstance(self.provider, SerpApiHotelAdapter) and self.provider.is_configured():
            envelope = await cached_provider_search(
                "serpapi_hotels", "search", HotelOption, search, parameters, force_refresh=force_refresh,
            )
        elif isinstance(self.provider, HotelbedsHotelAdapter) and self.provider.is_configured():
            envelope = await cached_provider_search(
                "hotelbeds", self.provider.environment, HotelOption, search, parameters, force_refresh=force_refresh,
            )
        else:
            envelope = await search()

        if envelope.status != AgentStatus.SUCCESS or not envelope.data:
            return envelope

        options = envelope.data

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
