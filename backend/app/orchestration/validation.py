from typing import List
from ..schemas import TripPlan, TripBrief


class ValidationService:
    @staticmethod
    def validate_plan(plan: TripPlan) -> List[str]:
        warnings: List[str] = []
        brief: TripBrief = plan.brief

        # 1. Date consistency
        if brief.start_date > brief.end_date:
            warnings.append("Date mismatch: start date is after end date.")

        # 2. Flight alignment
        if plan.selected_flights:
            for flight in plan.selected_flights:
                if flight.departure_time.date() < brief.start_date:
                    warnings.append(f"Flight {flight.flight_number} departs before trip start date.")

        # 3. Accommodation alignment
        if plan.selected_hotel:
            expected_nights = (brief.end_date - brief.start_date).days
            if plan.selected_hotel.nights < expected_nights:
                warnings.append(f"Hotel nights ({plan.selected_hotel.nights}) are fewer than trip duration ({expected_nights} nights).")

        # 4. Budget check
        if plan.budget and not plan.budget.is_within_budget:
            warnings.append(f"Plan exceeds budget by {plan.budget.currency.value} {abs(plan.budget.remaining_balance):.2f}.")

        # 5. Missing components
        if not plan.flight_options:
            warnings.append("No flight options retrieved or research failed.")
        if not plan.hotel_options:
            warnings.append("No accommodation options retrieved or research failed.")
        if not plan.activity_options:
            warnings.append("No activities retrieved for destination.")

        return warnings
