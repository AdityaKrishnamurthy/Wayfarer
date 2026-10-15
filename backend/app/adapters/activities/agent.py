from functools import partial
from typing import List, Optional, Set
from ...schemas import (
    TripBrief,
    ActivityOption,
    AgentResultEnvelope,
    AgentStatus,
)
from ...services.provider_cache import cached_provider_search
from .base import ActivitiesProvider
from .demo import DemoActivitiesAdapter
from .opentripmap import OpenTripMapAdapter


class ActivitiesAgent:
    def __init__(self, provider: Optional[ActivitiesProvider] = None):
        if provider:
            self.provider = provider
        else:
            live = OpenTripMapAdapter()
            self.provider = live if live.is_configured() else DemoActivitiesAdapter()

    async def execute(self, brief: TripBrief, *, force_refresh: bool = False) -> AgentResultEnvelope[List[ActivityOption]]:
        parameters = dict(
            destination=brief.destination,
            interests=brief.interests,
            pace=brief.pace,
            currency=brief.currency,
        )
        search = partial(self.provider.search_activities, **parameters)
        if isinstance(self.provider, OpenTripMapAdapter) and self.provider.is_configured():
            envelope = await cached_provider_search(
                "opentripmap", self.provider.provider_name, ActivityOption, search, parameters, force_refresh=force_refresh,
            )
        else:
            envelope = await search()

        if envelope.status != AgentStatus.SUCCESS or not envelope.data:
            return envelope

        options = envelope.data

        # 1. Deduplicate by normalized title
        seen_titles: Set[str] = set()
        unique_options: List[ActivityOption] = []
        for opt in options:
            norm_title = opt.title.lower().strip()
            if norm_title not in seen_titles:
                seen_titles.add(norm_title)
                unique_options.append(opt)

        # 2. Score by interest match
        brief_interests_lower = [i.lower() for i in brief.interests]

        def score_activity(act: ActivityOption) -> float:
            score = 10.0  # Base score
            # Tag match
            for tag in act.tags:
                if tag.lower() in brief_interests_lower:
                    score += 25.0
            # Category match
            if act.category.lower() in brief_interests_lower:
                score += 30.0
            return score

        sorted_options = sorted(unique_options, key=score_activity, reverse=True)

        return AgentResultEnvelope[List[ActivityOption]](
            agent_name="Local explorer",
            status=AgentStatus.SUCCESS,
            data=sorted_options,
            sources=envelope.sources,
            warnings=envelope.warnings,
            duration_ms=envelope.duration_ms,
        )
