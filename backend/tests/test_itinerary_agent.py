import pytest
from datetime import date
from app.schemas import TripBrief, Currency, TravelPace, Freshness, AgentStatus
from app.adapters.flights import DemoFlightAdapter
from app.adapters.hotels import DemoHotelAdapter
from app.adapters.activities import DemoActivitiesAdapter
from app.adapters.itinerary import ItineraryAgent


@pytest.fixture
def sample_brief():
    return TripBrief(
        id="trip_itin_1",
        origin="London, UK",
        destination="Kyoto, Japan",
        start_date=date(2027, 4, 10),
        end_date=date(2027, 4, 16),  # 7 days total (10, 11, 12, 13, 14, 15, 16)
        travellers_count=2,
        currency=Currency.USD,
        budget=4000.0,
        interests=["culinary", "culture"],
        pace=TravelPace.BALANCED,
        hard_constraints=[],
        soft_preferences=[],
        confirmed_by_user=True,
    )


def test_itinerary_agent_construction(sample_brief):
    import asyncio
    flight_env = asyncio.run(DemoFlightAdapter().search_flights("London", "Kyoto", sample_brief.start_date, sample_brief.end_date))
    hotel_env = asyncio.run(DemoHotelAdapter().search_hotels("Kyoto", sample_brief.start_date, sample_brief.end_date))
    act_env = asyncio.run(DemoActivitiesAdapter().search_activities("Kyoto", sample_brief.interests))

    agent = ItineraryAgent()
    itin_env = asyncio.run(agent.execute(
        brief=sample_brief,
        flights=flight_env.data,
        hotel=hotel_env.data[0],
        activities=act_env.data,
    ))

    assert itin_env.status == AgentStatus.SUCCESS
    plan = itin_env.data
    assert plan.total_days == 7
    assert len(plan.days) == 7

    # Check Day 1 arrival slot
    day_1 = plan.days[0]
    assert day_1.day_number == 1
    assert day_1.date == date(2027, 4, 10)
    assert any("Arrival" in slot.title for slot in day_1.slots)

    # Check Last Day departure slot
    day_last = plan.days[-1]
    assert day_last.day_number == 7
    assert day_last.date == date(2027, 4, 16)
    assert any("Departure" in slot.title or "Check-out" in slot.title for slot in day_last.slots)

    # Check no duplicate activity IDs used
    used_act_ids = []
    for day in plan.days:
        for slot in day.slots:
            if slot.activity:
                used_act_ids.append(slot.activity.id)
    assert len(used_act_ids) == len(set(used_act_ids))
