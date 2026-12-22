from functools import partial
from typing import List, Optional
from ...schemas import (
    TripBrief,
    FlightOption,
    AgentResultEnvelope,
    AgentStatus,
)
from ...services.provider_cache import cached_provider_search
from .base import FlightProvider
from .demo import DemoFlightAdapter
from .duffel import DuffelFlightAdapter
from .serpapi import SerpApiFlightAdapter


class FlightAgent:
    def __init__(self, provider: Optional[FlightProvider] = None):
        if provider:
            self.provider = provider
        else:
            duffel = DuffelFlightAdapter()
            serpapi = SerpApiFlightAdapter()
            self.provider = serpapi if serpapi.is_configured() else (duffel if duffel.is_configured() else DemoFlightAdapter())

    async def execute(self, brief: TripBrief, *, force_refresh: bool = False) -> AgentResultEnvelope[List[FlightOption]]:
        parameters = dict(
            origin=brief.origin,
            destination=brief.destination,
            departure_date=brief.start_date,
            return_date=brief.end_date,
            travellers=brief.travellers_count,
            currency=brief.currency,
        )
        search = partial(self.provider.search_flights, **parameters)
        if isinstance(self.provider, SerpApiFlightAdapter) and self.provider.is_configured():
            envelope = await cached_provider_search(
                "serpapi_flights", "search", FlightOption, search, parameters, force_refresh=force_refresh,
            )
        elif isinstance(self.provider, DuffelFlightAdapter) and self.provider.is_configured():
            mode = "test" if (self.provider.access_token or "").startswith("duffel_test_") else "live"
            envelope = await cached_provider_search(
                "duffel", mode, FlightOption, search, parameters, force_refresh=force_refresh,
            )
        else:
            envelope = await search()

        if envelope.status != AgentStatus.SUCCESS or not envelope.data:
            return envelope

        options = envelope.data

        # Rank options based on user preferences and hard constraints
        # Check for non-stop preference
        prefers_nonstop = any("non-stop" in c.lower() or "direct" in c.lower() for c in brief.hard_constraints + brief.soft_preferences)

        def score_option(opt: FlightOption) -> float:
            score = 0.0
            # Lower price is better (up to 50 pts)
            if brief.budget > 0:
                price_ratio = opt.price / brief.budget
                score += max(0, (1.0 - price_ratio) * 50)

            # Direct flights preferred if requested
            if prefers_nonstop and opt.stops == 0:
                score += 30
            elif opt.stops == 0:
                score += 15

            # Shorter duration preferred (up to 20 pts)
            score += max(0, 20 - (opt.duration_minutes / 60))
            return score

        sorted_options = sorted(options, key=score_option, reverse=True)

        return AgentResultEnvelope[List[FlightOption]](
            agent_name="Flight researcher",
            status=AgentStatus.SUCCESS,
            data=sorted_options,
            sources=envelope.sources,
            warnings=envelope.warnings,
            duration_ms=envelope.duration_ms,
        )
