from datetime import datetime
from typing import List
import uuid
from ...schemas import (
    ActivityOption,
    Currency,
    Freshness,
    ProviderSource,
    AgentResultEnvelope,
    AgentStatus,
    TravelPace,
)
from .base import ActivitiesProvider


class DemoActivitiesAdapter(ActivitiesProvider):
    async def search_activities(
        self,
        destination: str,
        interests: List[str],
        pace: TravelPace = TravelPace.BALANCED,
        currency: Currency = Currency.USD,
    ) -> AgentResultEnvelope[List[ActivityOption]]:
        dest_clean = destination.split(",")[0].strip()
        multiplier = 83.0 if currency == Currency.INR else (0.92 if currency == Currency.EUR else (0.78 if currency == Currency.GBP else (150.0 if currency == Currency.JPY else 1.0)))

        source = ProviderSource(
            provider="Demo Destination Discovery",
            external_id="DEMO-ACT-FEED",
            url=f"https://demo.wayfarer.dev/places/{dest_clean.lower()}",
            retrieved_at=datetime.utcnow(),
            freshness=Freshness.DEMO,
        )

        # Diverse activity catalogue
        items = [
            ActivityOption(
                id=f"act_{uuid.uuid4().hex[:8]}",
                title=f"{dest_clean} Historic Heritage Shrine & Ancient Trail",
                description="Explore thousand-year-old stone shrines, scenic mountain torii gates, and tranquil cedar forests.",
                location=f"{dest_clean} Highland District",
                category="culture",
                estimated_duration_minutes=150,
                cost=0.0,  # Free admission
                currency=currency,
                booking_required=False,
                source=source,
                tags=["culture", "temples", "history", "nature", "scenic"],
            ),
            ActivityOption(
                id=f"act_{uuid.uuid4().hex[:8]}",
                title="Traditional Culinary Tasting & Market Walk",
                description="Sample regional delicacies, artisan teas, seasonal pickles, and fresh street bites with local food experts.",
                location=f"{dest_clean} Historic Market Hall",
                category="culinary",
                estimated_duration_minutes=120,
                cost=round(45.0 * multiplier, 2),
                currency=currency,
                booking_required=True,
                source=source,
                tags=["food", "culinary", "market", "tasting"],
            ),
            ActivityOption(
                id=f"act_{uuid.uuid4().hex[:8]}",
                title="Zen Garden & Classical Tea Ceremony Experience",
                description="Participate in an authentic seasonal matcha ritual overlooking a tranquil dry-landscape stone garden.",
                location=f"{dest_clean} Temple Quarter",
                category="culture",
                estimated_duration_minutes=90,
                cost=round(30.0 * multiplier, 2),
                currency=currency,
                booking_required=True,
                source=source,
                tags=["culture", "relaxation", "tea", "history", "gardens"],
            ),
            ActivityOption(
                id=f"act_{uuid.uuid4().hex[:8]}",
                title="Bamboo Forest & Riverside Scenic Stroll",
                description="A peaceful walking route winding through towering bamboo stalks, riverside willow paths, and heritage bridges.",
                location=f"{dest_clean} Western Foothills",
                category="nature",
                estimated_duration_minutes=120,
                cost=0.0,
                currency=currency,
                booking_required=False,
                source=source,
                tags=["nature", "hiking", "scenic", "relaxation"],
            ),
            ActivityOption(
                id=f"act_{uuid.uuid4().hex[:8]}",
                title="Contemporary Art & Modern Craft Museum",
                description="Discover dynamic modern regional arts, contemporary sculpture galleries, and seasonal interactive installations.",
                location=f"{dest_clean} Arts District",
                category="art",
                estimated_duration_minutes=120,
                cost=round(18.0 * multiplier, 2),
                currency=currency,
                booking_required=False,
                source=source,
                tags=["art", "museums", "culture"],
            ),
        ]

        return AgentResultEnvelope[List[ActivityOption]](
            agent_name="Local explorer",
            status=AgentStatus.SUCCESS,
            data=items,
            sources=[source],
            warnings=["Demonstration data: attraction hours and admission pricing are illustrative."],
            duration_ms=35,
        )
