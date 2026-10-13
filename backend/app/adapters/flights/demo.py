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
from .base import FlightProvider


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
        dep_time_1 = datetime.combine(departure_date, time(9, 30))
        arr_time_1 = dep_time_1 + timedelta(hours=11, minutes=45)

        dep_time_2 = datetime.combine(departure_date, time(13, 15))
        arr_time_2 = dep_time_2 + timedelta(hours=14, minutes=20)

        dep_time_3 = datetime.combine(departure_date, time(22, 0))
        arr_time_3 = dep_time_3 + timedelta(hours=12, minutes=10)

        # Base prices per traveller adjusted for currency
        multiplier = 83.0 if currency == Currency.INR else (0.92 if currency == Currency.EUR else (0.78 if currency == Currency.GBP else (150.0 if currency == Currency.JPY else 1.0)))
        base_price_1 = round(780.0 * multiplier * travellers, 2)
        base_price_2 = round(620.0 * multiplier * travellers, 2)
        base_price_3 = round(890.0 * multiplier * travellers, 2)

        source_1 = ProviderSource(
            provider="Demo Flight Feed",
            external_id="DEMO-FL-001",
            url="https://demo.wayfarer.dev/flights/JL042",
            retrieved_at=datetime.utcnow(),
            freshness=Freshness.DEMO,
        )
        source_2 = ProviderSource(
            provider="Demo Flight Feed",
            external_id="DEMO-FL-002",
            url="https://demo.wayfarer.dev/flights/QR128",
            retrieved_at=datetime.utcnow(),
            freshness=Freshness.DEMO,
        )
        source_3 = ProviderSource(
            provider="Demo Flight Feed",
            external_id="DEMO-FL-003",
            url="https://demo.wayfarer.dev/flights/NH218",
            retrieved_at=datetime.utcnow(),
            freshness=Freshness.DEMO,
        )

        options = [
            FlightOption(
                id=f"fl_{uuid.uuid4().hex[:8]}",
                airline="Japan Airlines",
                flight_number="JL042",
                departure_airport=f"{origin[:3].upper()} Airport",
                arrival_airport=f"{destination[:3].upper()} Intl",
                departure_time=dep_time_1,
                arrival_time=arr_time_1,
                duration_minutes=705,
                stops=0,
                price=base_price_1,
                currency=currency,
                cabin_class="economy",
                segments=[
                    FlightSegment(
                        departure_airport=f"{origin[:3].upper()} Airport",
                        arrival_airport=f"{destination[:3].upper()} Intl",
                        departure_time=dep_time_1,
                        arrival_time=arr_time_1,
                        carrier="Japan Airlines",
                        flight_number="JL042",
                        duration_minutes=705,
                    )
                ],
                source=source_1,
            ),
            FlightOption(
                id=f"fl_{uuid.uuid4().hex[:8]}",
                airline="Qatar Airways",
                flight_number="QR128",
                departure_airport=f"{origin[:3].upper()} Airport",
                arrival_airport=f"{destination[:3].upper()} Intl",
                departure_time=dep_time_2,
                arrival_time=arr_time_2,
                duration_minutes=860,
                stops=1,
                price=base_price_2,
                currency=currency,
                cabin_class="economy",
                segments=[
                    FlightSegment(
                        departure_airport=f"{origin[:3].upper()} Airport",
                        arrival_airport="DOH",
                        departure_time=dep_time_2,
                        arrival_time=dep_time_2 + timedelta(hours=6, minutes=30),
                        carrier="Qatar Airways",
                        flight_number="QR128",
                        duration_minutes=390,
                    ),
                    FlightSegment(
                        departure_airport="DOH",
                        arrival_airport=f"{destination[:3].upper()} Intl",
                        departure_time=dep_time_2 + timedelta(hours=8, minutes=30),
                        arrival_time=arr_time_2,
                        carrier="Qatar Airways",
                        flight_number="QR812",
                        duration_minutes=470,
                    ),
                ],
                source=source_2,
            ),
            FlightOption(
                id=f"fl_{uuid.uuid4().hex[:8]}",
                airline="All Nippon Airways",
                flight_number="NH218",
                departure_airport=f"{origin[:3].upper()} Airport",
                arrival_airport=f"{destination[:3].upper()} Intl",
                departure_time=dep_time_3,
                arrival_time=arr_time_3,
                duration_minutes=730,
                stops=0,
                price=base_price_3,
                currency=currency,
                cabin_class="economy",
                segments=[
                    FlightSegment(
                        departure_airport=f"{origin[:3].upper()} Airport",
                        arrival_airport=f"{destination[:3].upper()} Intl",
                        departure_time=dep_time_3,
                        arrival_time=arr_time_3,
                        carrier="All Nippon Airways",
                        flight_number="NH218",
                        duration_minutes=730,
                    )
                ],
                source=source_3,
            ),
        ]

        return AgentResultEnvelope[List[FlightOption]](
            agent_name="Flight researcher",
            status=AgentStatus.SUCCESS,
            data=options,
            sources=[source_1, source_2, source_3],
            warnings=["Demonstration data: flight availability and pricing are illustrative."],
            duration_ms=45,
        )
