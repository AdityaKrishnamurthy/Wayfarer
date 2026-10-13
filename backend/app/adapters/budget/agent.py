from typing import List, Optional
from ...schemas import (
    TripBrief,
    FlightOption,
    HotelOption,
    ActivityOption,
    ItineraryPlan,
    BudgetSummary,
    AgentResultEnvelope,
    AgentStatus,
)
from .engine import BudgetEngine


class BudgetAgent:
    def __init__(self):
        self.engine = BudgetEngine()

    async def execute(
        self,
        brief: TripBrief,
        selected_flight: Optional[FlightOption],
        flight_options: List[FlightOption],
        selected_hotel: Optional[HotelOption],
        hotel_options: List[HotelOption],
        selected_activities: List[ActivityOption],
        itinerary: Optional[ItineraryPlan] = None,
    ) -> AgentResultEnvelope[BudgetSummary]:
        summary = self.engine.calculate_budget(
            brief=brief,
            selected_flight=selected_flight,
            selected_hotel=selected_hotel,
            selected_activities=selected_activities,
            itinerary=itinerary,
        )

        suggestions: List[str] = []

        if not summary.is_within_budget:
            deficit = abs(summary.remaining_balance)
            suggestions.append(f"Estimated costs exceed target budget by {summary.currency.value} {deficit:.2f}.")

            # Check if cheaper flight option exists
            if selected_flight and flight_options:
                cheaper_flights = [f for f in flight_options if f.price < selected_flight.price]
                if cheaper_flights:
                    diff = selected_flight.price - cheaper_flights[0].price
                    suggestions.append(
                        f"Switching to {cheaper_flights[0].airline} ({cheaper_flights[0].stops} stop) saves {summary.currency.value} {diff:.2f}."
                    )

            # Check if cheaper hotel exists
            if selected_hotel and hotel_options:
                cheaper_hotels = [h for h in hotel_options if h.total_price < selected_hotel.total_price]
                if cheaper_hotels:
                    diff = selected_hotel.total_price - cheaper_hotels[0].total_price
                    suggestions.append(
                        f"Choosing {cheaper_hotels[0].name} saves {summary.currency.value} {diff:.2f} on accommodation."
                    )
        else:
            surplus = summary.remaining_balance
            suggestions.append(
                f"Trip plan is within target budget with a healthy cushion of {summary.currency.value} {surplus:.2f}."
            )
            if surplus > 200.0:
                suggestions.append(
                    f"Surplus allows room for premier dining, private local guiding, or flexible travel insurance."
                )

        summary.trade_off_suggestions = suggestions

        return AgentResultEnvelope[BudgetSummary](
            agent_name="Budget analyst",
            status=AgentStatus.SUCCESS,
            data=summary,
            warnings=["All arithmetic is computed deterministically in code."],
            duration_ms=15,
        )
