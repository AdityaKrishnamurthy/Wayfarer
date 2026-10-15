from datetime import date
from typing import List
import uuid
from ...schemas import (
    HotelOption,
    Currency,
    Freshness,
    ProviderSource,
    AgentResultEnvelope,
    AgentStatus,
)
from ..demo_pricing import demo_amount, DEMO_PRICE_WARNING
from .base import HotelProvider
from ...schemas.common import utc_now

# Generic, destination-neutral sample stays (name pattern, area, rating, base nightly rate, amenities, cancellation)
DEMO_STAYS = [
    ("{city} Central Hotel", "City centre, {city}", 4.4, 150.0,
     ["Breakfast included", "Free Wi-Fi", "24-hour reception"], "Free cancellation up to 48 hours before check-in"),
    ("{city} Garden Guesthouse", "Residential quarter, {city}", 4.6, 105.0,
     ["Garden terrace", "Free Wi-Fi", "Shared kitchen"], "Free cancellation up to 7 days before check-in"),
    ("{city} Grand Plaza", "Main square, {city}", 4.8, 230.0,
     ["Spa", "Restaurant", "Concierge", "Free Wi-Fi"], "Non-refundable rate"),
]


class DemoHotelAdapter(HotelProvider):
    async def search_hotels(
        self,
        destination: str,
        check_in: date,
        check_out: date,
        guests: int = 1,
        currency: Currency = Currency.USD,
    ) -> AgentResultEnvelope[List[HotelOption]]:
        nights = max(1, (check_out - check_in).days)
        city = destination.split(",")[0].strip() or destination
        rooms = max(1, (max(1, guests) + 1) // 2)

        options: List[HotelOption] = []
        sources: List[ProviderSource] = []
        for index, (name, area, rating, base_rate, amenities, cancellation) in enumerate(DEMO_STAYS, start=101):
            source = ProviderSource(
                provider="Demo Accommodations Network",
                external_id=f"DEMO-HTL-{index}",
                retrieved_at=utc_now(),
                freshness=Freshness.DEMO,
            )
            sources.append(source)
            nightly = demo_amount(base_rate * rooms, currency)
            options.append(
                HotelOption(
                    id=f"htl_{uuid.uuid4().hex[:8]}",
                    name=name.format(city=city),
                    location=area.format(city=city),
                    rating=rating,
                    price_per_night=nightly,
                    nights=nights,
                    total_price=round(nightly * nights, 2),
                    currency=currency,
                    amenities=amenities,
                    cancellation_policy=cancellation,
                    source=source,
                )
            )

        return AgentResultEnvelope[List[HotelOption]](
            agent_name="Stay researcher",
            status=AgentStatus.SUCCESS,
            data=options,
            sources=sources,
            warnings=["Demonstration data: sample properties; availability and nightly pricing are illustrative.", DEMO_PRICE_WARNING],
            duration_ms=40,
        )
