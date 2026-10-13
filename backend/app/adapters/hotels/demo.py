from datetime import date, datetime
from typing import Optional, List
import uuid
from ...schemas import (
    HotelOption,
    Currency,
    Freshness,
    ProviderSource,
    AgentResultEnvelope,
    AgentStatus,
)
from .base import HotelProvider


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

        # Base nightly rates adjusted for currency
        multiplier = 83.0 if currency == Currency.INR else (0.92 if currency == Currency.EUR else (0.78 if currency == Currency.GBP else (150.0 if currency == Currency.JPY else 1.0)))

        source_1 = ProviderSource(
            provider="Demo Accommodations Network",
            external_id="DEMO-HTL-101",
            url=f"https://demo.wayfarer.dev/hotels/{destination.lower().replace(' ', '-')}/traditional-ryokan",
            retrieved_at=datetime.utcnow(),
            freshness=Freshness.DEMO,
        )
        source_2 = ProviderSource(
            provider="Demo Accommodations Network",
            external_id="DEMO-HTL-102",
            url=f"https://demo.wayfarer.dev/hotels/{destination.lower().replace(' ', '-')}/botanical-boutique",
            retrieved_at=datetime.utcnow(),
            freshness=Freshness.DEMO,
        )
        source_3 = ProviderSource(
            provider="Demo Accommodations Network",
            external_id="DEMO-HTL-103",
            url=f"https://demo.wayfarer.dev/hotels/{destination.lower().replace(' ', '-')}/heritage-central",
            retrieved_at=datetime.utcnow(),
            freshness=Freshness.DEMO,
        )

        rate_1 = round(165.0 * multiplier, 2)
        rate_2 = round(120.0 * multiplier, 2)
        rate_3 = round(210.0 * multiplier, 2)

        options = [
            HotelOption(
                id=f"htl_{uuid.uuid4().hex[:8]}",
                name=f"{destination.split(',')[0]} Heritage Ryokan & Garden",
                location=f"Central {destination.split(',')[0]}, Historic Quarter",
                rating=4.8,
                price_per_night=rate_1,
                nights=nights,
                total_price=round(rate_1 * nights, 2),
                currency=currency,
                amenities=["Traditional Onsen/Bath", "Complimentary Breakfast", "Free High-Speed Wi-Fi", "Garden View"],
                cancellation_policy="Free cancellation up to 48 hours before check-in",
                source=source_1,
            ),
            HotelOption(
                id=f"htl_{uuid.uuid4().hex[:8]}",
                name=f"{destination.split(',')[0]} Botanical Boutique Hotel",
                location=f"Riverside {destination.split(',')[0]}",
                rating=4.6,
                price_per_night=rate_2,
                nights=nights,
                total_price=round(rate_2 * nights, 2),
                currency=currency,
                amenities=["Tea Lounge", "Bicycle Rental", "Free Wi-Fi", "Air Conditioning"],
                cancellation_policy="Free cancellation up to 7 days before check-in",
                source=source_2,
            ),
            HotelOption(
                id=f"htl_{uuid.uuid4().hex[:8]}",
                name=f"The Grand Imperial {destination.split(',')[0]}",
                location=f"Downtown {destination.split(',')[0]}",
                rating=4.9,
                price_per_night=rate_3,
                nights=nights,
                total_price=round(rate_3 * nights, 2),
                currency=currency,
                amenities=["Spa & Wellness Centre", "Rooftop Restaurant", "Concierge Service", "Free Wi-Fi"],
                cancellation_policy="Non-refundable rate (standard flexible rate available at +10%)",
                source=source_3,
            ),
        ]

        return AgentResultEnvelope[List[HotelOption]](
            agent_name="Stay researcher",
            status=AgentStatus.SUCCESS,
            data=options,
            sources=[source_1, source_2, source_3],
            warnings=["Demonstration data: accommodation availability and nightly pricing are illustrative."],
            duration_ms=40,
        )
