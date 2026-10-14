from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional
from ...schemas import (
    TripBrief,
    FlightOption,
    HotelOption,
    ActivityOption,
    ItineraryPlan,
    BudgetSummary,
    BudgetItem,
    Currency,
    Freshness,
)


def to_decimal(val: float) -> Decimal:
    return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class BudgetEngine:
    @staticmethod
    def calculate_budget(
        brief: TripBrief,
        selected_flight: Optional[FlightOption],
        selected_hotel: Optional[HotelOption],
        selected_activities: List[ActivityOption],
        itinerary: Optional[ItineraryPlan] = None,
        contingency_percent: float = 0.08,
    ) -> BudgetSummary:
        items: List[BudgetItem] = []
        target_budget_dec = to_decimal(brief.budget)

        # 1. Flight calculation
        flight_cost_dec = Decimal("0.00")
        if selected_flight:
            flight_cost_dec = to_decimal(selected_flight.price)
            items.append(
                BudgetItem(
                    category="flights",
                    description=f"{selected_flight.airline} ({selected_flight.flight_number}) - {selected_flight.departure_airport} to {selected_flight.arrival_airport}",
                    amount=float(flight_cost_dec),
                    currency=brief.currency,
                    is_estimated=selected_flight.source.freshness != Freshness.LIVE,
                )
            )

        # 2. Hotel calculation
        hotel_cost_dec = Decimal("0.00")
        if selected_hotel:
            hotel_cost_dec = to_decimal(selected_hotel.total_price)
            items.append(
                BudgetItem(
                    category="accommodation",
                    description=f"{selected_hotel.name} ({selected_hotel.nights} nights @ {selected_hotel.price_per_night:.2f}/night)",
                    amount=float(hotel_cost_dec),
                    currency=brief.currency,
                    is_estimated=selected_hotel.source.freshness != Freshness.LIVE,
                )
            )

        # 3. Activities calculation
        activities_cost_dec = Decimal("0.00")
        # Sum from itinerary if present, otherwise from selected activities
        acts_to_sum = selected_activities
        if itinerary:
            acts_from_itin = []
            for day in itinerary.days:
                for slot in day.slots:
                    if slot.activity and slot.activity not in acts_from_itin:
                        acts_from_itin.append(slot.activity)
            if acts_from_itin:
                acts_to_sum = acts_from_itin

        for act in acts_to_sum:
            act_cost = to_decimal(act.cost)
            activities_cost_dec += act_cost
            items.append(
                BudgetItem(
                    category="activities",
                    description=f"{act.title} ({act.category})" + ("" if act.cost_known else " - admission price not listed"),
                    amount=float(act_cost),
                    currency=brief.currency,
                    is_estimated=(not act.cost_known) or act.cost == 0.0 or act.source.freshness != Freshness.LIVE,
                )
            )

        # 4. Contingency and incidentals calculation
        subtotal_dec = flight_cost_dec + hotel_cost_dec + activities_cost_dec
        contingency_dec = (subtotal_dec * Decimal(str(contingency_percent))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        items.append(
            BudgetItem(
                category="contingency",
                description=f"Local transit, dining buffers & contingency ({int(contingency_percent * 100)}%)",
                amount=float(contingency_dec),
                currency=brief.currency,
                is_estimated=True,
            )
        )

        total_estimated_dec = subtotal_dec + contingency_dec
        remaining_balance_dec = target_budget_dec - total_estimated_dec
        is_within_budget = remaining_balance_dec >= Decimal("0.00")

        return BudgetSummary(
            total_budget=float(target_budget_dec),
            currency=brief.currency,
            flight_cost=float(flight_cost_dec),
            hotel_cost=float(hotel_cost_dec),
            activities_cost=float(activities_cost_dec),
            contingency_allowance=float(contingency_dec),
            total_estimated_cost=float(total_estimated_dec),
            remaining_balance=float(remaining_balance_dec),
            is_within_budget=is_within_budget,
            items=items,
            trade_off_suggestions=[],
        )
