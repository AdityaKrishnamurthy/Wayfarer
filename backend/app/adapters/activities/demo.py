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
from ..demo_pricing import demo_amount, DEMO_PRICE_WARNING
from .base import ActivitiesProvider

# Destination-neutral sample experiences (title, description, location, category, minutes, base cost, booking, tags)
DEMO_ACTIVITIES = [
    ("{city} Old Town Walking Tour",
     "A self-guided loop through the historic centre, its main squares and landmark buildings.",
     "Historic centre, {city}", "history", 150, 0.0, False, ["history", "culture", "architecture", "walking"]),
    ("Local Food Market Tasting",
     "Sample regional specialities and street food at a central market with a local guide.",
     "Central market, {city}", "culinary", 120, 45.0, True, ["food", "culinary", "markets"]),
    ("{city} City Museum",
     "Permanent collection covering the city's history, art and everyday life.",
     "Museum quarter, {city}", "museum", 120, 18.0, False, ["museums", "art", "history"]),
    ("Riverside & Park Stroll",
     "An easy-paced walk through the largest green space and along the waterfront.",
     "Parks district, {city}", "nature", 90, 0.0, False, ["nature", "parks", "relaxed"]),
    ("Evening Cooking Class",
     "Hands-on class preparing three regional dishes, followed by a shared dinner.",
     "Culinary school, {city}", "culinary", 180, 70.0, True, ["food", "culinary", "hands-on"]),
]


class DemoActivitiesAdapter(ActivitiesProvider):
    async def search_activities(
        self,
        destination: str,
        interests: List[str],
        pace: TravelPace = TravelPace.BALANCED,
        currency: Currency = Currency.USD,
    ) -> AgentResultEnvelope[List[ActivityOption]]:
        city = destination.split(",")[0].strip() or destination
        source = ProviderSource(
            provider="Demo Destination Discovery",
            external_id="DEMO-ACT-FEED",
            retrieved_at=datetime.utcnow(),
            freshness=Freshness.DEMO,
        )

        items = [
            ActivityOption(
                id=f"act_{uuid.uuid4().hex[:8]}",
                title=title.format(city=city),
                description=description,
                location=location.format(city=city),
                category=category,
                estimated_duration_minutes=minutes,
                cost=demo_amount(base_cost, currency),
                currency=currency,
                booking_required=booking,
                source=source,
                tags=tags,
            )
            for title, description, location, category, minutes, base_cost, booking, tags in DEMO_ACTIVITIES
        ]

        return AgentResultEnvelope[List[ActivityOption]](
            agent_name="Local explorer",
            status=AgentStatus.SUCCESS,
            data=items,
            sources=[source],
            warnings=["Demonstration data: sample experiences; hours and admission pricing are illustrative.", DEMO_PRICE_WARNING],
            duration_ms=35,
        )
