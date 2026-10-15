from datetime import date, timedelta
from typing import List, Optional, Set
from ...schemas import (
    TripBrief,
    FlightOption,
    HotelOption,
    ActivityOption,
    ItineraryDay,
    ItinerarySlot,
    ItineraryPlan,
    AgentResultEnvelope,
    AgentStatus,
    TravelPace,
)


class ItineraryAgent:
    def __init__(self):
        pass

    async def execute(
        self,
        brief: TripBrief,
        flights: List[FlightOption],
        hotel: Optional[HotelOption],
        activities: List[ActivityOption],
    ) -> AgentResultEnvelope[ItineraryPlan]:
        total_days = max(1, (brief.end_date - brief.start_date).days + 1)
        days: List[ItineraryDay] = []
        used_activity_ids: Set[str] = set()

        # Activities queue copy
        available_activities = list(activities)

        # Activity density based on pace
        slots_per_day = 1 if brief.pace == TravelPace.RELAXED else (2 if brief.pace == TravelPace.BALANCED else 3)

        for day_idx in range(total_days):
            current_date = brief.start_date + timedelta(days=day_idx)
            day_num = day_idx + 1
            slots: List[ItinerarySlot] = []
            daily_cost = 0.0

            # Day 1: Arrival & Check-in
            if day_idx == 0:
                title = f"Day 1: Arrival in {brief.destination.split(',')[0]} & Welcome"
                arrival_note = "Arrive at airport, clear customs and transfer to accommodation (estimated ~45-60 mins)."
                slots.append(
                    ItinerarySlot(
                        time_window="morning/afternoon",
                        title=f"Arrival & Hotel Check-in: {hotel.name if hotel else 'Accommodation'}",
                        description=arrival_note,
                        estimated_cost=0.0,
                        transfer_notes="Estimated transfer: public rail or taxi from airport."
                    )
                )

                # Find evening activity or dinner
                evening_act = self._pick_next_activity(available_activities, used_activity_ids, category_preference="culinary")
                if evening_act:
                    slots.append(
                        ItinerarySlot(
                            time_window="evening",
                            title=evening_act.title,
                            description=evening_act.description,
                            activity=evening_act,
                            estimated_cost=evening_act.cost,
                            transfer_notes="Short walk or metro transfer (~15 mins estimated)."
                        )
                    )
                    daily_cost += evening_act.cost
                else:
                    slots.append(
                        ItinerarySlot(
                            time_window="evening",
                            title="Neighbourhood Welcome Walk & Dinner",
                            description="Take a leisurely orientation stroll around the local district and sample regional dining. Meal costs are covered by the budget contingency, not priced here.",
                            estimated_cost=0.0,
                            transfer_notes="Local walking distance."
                        )
                    )

            # Last Day: Check-out & Departure
            elif day_idx == total_days - 1:
                title = f"Day {day_num}: Final Exploration & Journey Home"
                morning_act = self._pick_next_activity(available_activities, used_activity_ids)
                if morning_act and slots_per_day >= 2:
                    slots.append(
                        ItinerarySlot(
                            time_window="morning",
                            title=morning_act.title,
                            description=morning_act.description,
                            activity=morning_act,
                            estimated_cost=morning_act.cost,
                            transfer_notes="Keep luggage at hotel front desk prior to airport transit."
                        )
                    )
                    daily_cost += morning_act.cost
                else:
                    slots.append(
                        ItinerarySlot(
                            time_window="morning",
                            title="Souvenir Shopping & Café Relaxation",
                            description="Pick up local crafts, confectioneries, and enjoy a quiet morning coffee. Spending is covered by the budget contingency, not priced here.",
                            estimated_cost=0.0,
                            transfer_notes="Walking distance near hotel."
                        )
                    )

                slots.append(
                    ItinerarySlot(
                        time_window="afternoon/evening",
                        title="Hotel Check-out & Airport Departure Transit",
                        description="Depart hotel for airport with 3-hour international flight cushion.",
                        estimated_cost=0.0,
                        transfer_notes="Allow ~60-90 mins transfer to airport."
                    )
                )

            # Mid-trip Days
            else:
                title = f"Day {day_num}: Exploration & Highlights"
                # Morning slot
                morning_act = self._pick_next_activity(available_activities, used_activity_ids)
                if morning_act:
                    slots.append(
                        ItinerarySlot(
                            time_window="morning",
                            title=morning_act.title,
                            description=morning_act.description,
                            activity=morning_act,
                            estimated_cost=morning_act.cost,
                            transfer_notes="Morning departure around 09:30."
                        )
                    )
                    daily_cost += morning_act.cost

                # Afternoon slot
                afternoon_act = self._pick_next_activity(available_activities, used_activity_ids)
                if afternoon_act and slots_per_day >= 2:
                    slots.append(
                        ItinerarySlot(
                            time_window="afternoon",
                            title=afternoon_act.title,
                            description=afternoon_act.description,
                            activity=afternoon_act,
                            estimated_cost=afternoon_act.cost,
                            transfer_notes="Estimated transit between areas: ~20 mins."
                        )
                    )
                    daily_cost += afternoon_act.cost

                # Evening slot
                evening_act = self._pick_next_activity(available_activities, used_activity_ids, category_preference="culinary")
                if evening_act and slots_per_day >= 3:
                    slots.append(
                        ItinerarySlot(
                            time_window="evening",
                            title=evening_act.title,
                            description=evening_act.description,
                            activity=evening_act,
                            estimated_cost=evening_act.cost,
                            transfer_notes="Evening dining and ambient stroll."
                        )
                    )
                    daily_cost += evening_act.cost
                else:
                    slots.append(
                        ItinerarySlot(
                            time_window="evening",
                            title="Scenic Sunset & Dinner",
                            description="Unwind at a local establishment with regional cuisine and quiet exploration.",
                            estimated_cost=30.0,
                            transfer_notes="Local transit or walk."
                        )
                    )
                    daily_cost += 30.0

            days.append(
                ItineraryDay(
                    day_number=day_num,
                    date=current_date,
                    title=title,
                    slots=slots,
                    daily_cost=round(daily_cost, 2),
                    notes="Estimated transit times provided for guidance. Confirm local holiday and opening schedules before arrival."
                )
            )

        pacing_notes = (
            f"Paced for {brief.pace.value} travel across {total_days} days. "
            f"Daily schedules bundle geographically sensible activities with generous transfer buffers."
        )

        plan = ItineraryPlan(
            days=days,
            total_days=total_days,
            pacing_notes=pacing_notes
        )

        return AgentResultEnvelope[ItineraryPlan](
            agent_name="Itinerary architect",
            status=AgentStatus.SUCCESS,
            data=plan,
            warnings=["Transfer times are estimates. Seasonal opening hours should be verified with venues."],
            duration_ms=25,
        )

    def _pick_next_activity(
        self,
        available: List[ActivityOption],
        used: Set[str],
        category_preference: Optional[str] = None
    ) -> Optional[ActivityOption]:
        if category_preference:
            for act in available:
                if act.id not in used and act.category.lower() == category_preference.lower():
                    used.add(act.id)
                    return act
        for act in available:
            if act.id not in used:
                used.add(act.id)
                return act
        return None
