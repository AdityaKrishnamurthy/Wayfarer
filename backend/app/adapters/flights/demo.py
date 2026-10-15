from datetime import date, datetime, time, timedelta
from typing import Optional, List
import uuid
from ...schemas import (
    FlightOption,
    FlightSegment,
    Currency,
    Freshness,
    ProviderSource,
    AgentResultEnvelope,
    AgentStatus,
)
from ..demo_pricing import demo_amount, DEMO_PRICE_WARNING
from .base import FlightProvider
from ...schemas.common import utc_now

# Fictional carriers only: demo data must never imply a real airline sells these fares.
# (label, flight number, departure time, duration minutes, stops, base fare per traveller)
DEMO_ITINERARIES = [
    ("Demo Air", "DM101", time(9, 30), 165, 0, 240.0),
    ("Sample Airways", "SA220", time(13, 15), 255, 1, 185.0),
    ("Placeholder Connect", "PC305", time(19, 40), 150, 0, 310.0),
]


def _place_label(place: str) -> str:
    # Show the city as typed; never fabricate an IATA code
    return place.split(",")[0].strip() or place


class DemoFlightAdapter(FlightProvider):
    async def search_flights(
        self,
        origin: str,
        destination: str,
        departure_date: date,
        return_date: Optional[date],
        travellers: int = 1,
        currency: Currency = Currency.USD,
    ) -> AgentResultEnvelope[List[FlightOption]]:
        origin_label = _place_label(origin)
        destination_label = _place_label(destination)
        trips = 2 if return_date else 1
        travellers = max(1, travellers)

        options: List[FlightOption] = []
        sources: List[ProviderSource] = []
        for index, (carrier, number, departs, duration, stops, base_fare) in enumerate(DEMO_ITINERARIES, start=1):
            dep = datetime.combine(departure_date, departs)
            arr = dep + timedelta(minutes=duration)
            source = ProviderSource(
                provider="Demo Flight Feed",
                external_id=f"DEMO-FL-00{index}",
                retrieved_at=utc_now(),
                freshness=Freshness.DEMO,
            )
            sources.append(source)
            if stops:
                first_leg = duration // 2 - 30
                layover_arr = dep + timedelta(minutes=first_leg)
                second_dep = layover_arr + timedelta(minutes=60)
                segments = [
                    FlightSegment(
                        departure_airport=origin_label, arrival_airport="Connection",
                        departure_time=dep, arrival_time=layover_arr,
                        carrier=carrier, flight_number=number, duration_minutes=first_leg,
                    ),
                    FlightSegment(
                        departure_airport="Connection", arrival_airport=destination_label,
                        departure_time=second_dep, arrival_time=arr,
                        carrier=carrier, flight_number=f"{number}B",
                        duration_minutes=int((arr - second_dep).total_seconds() // 60),
                    ),
                ]
            else:
                segments = [
                    FlightSegment(
                        departure_airport=origin_label, arrival_airport=destination_label,
                        departure_time=dep, arrival_time=arr,
                        carrier=carrier, flight_number=number, duration_minutes=duration,
                    )
                ]
            options.append(
                FlightOption(
                    id=f"fl_{uuid.uuid4().hex[:8]}",
                    airline=carrier,
                    flight_number=number,
                    departure_airport=origin_label,
                    arrival_airport=destination_label,
                    departure_time=dep,
                    arrival_time=arr,
                    duration_minutes=duration,
                    stops=stops,
                    price=demo_amount(base_fare * travellers * trips, currency),
                    currency=currency,
                    cabin_class="economy",
                    segments=segments,
                    source=source,
                )
            )

        return AgentResultEnvelope[List[FlightOption]](
            agent_name="Flight researcher",
            status=AgentStatus.SUCCESS,
            data=options,
            sources=sources,
            warnings=["Demonstration data: fictional carriers; flight availability and pricing are illustrative.", DEMO_PRICE_WARNING],
            duration_ms=45,
        )
