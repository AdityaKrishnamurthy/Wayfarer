import pytest
from datetime import date
from decimal import Decimal
from app.schemas import TripBrief, Currency, TravelPace, Freshness, AgentStatus
from app.adapters.flights import DemoFlightAdapter
from app.adapters.hotels import DemoHotelAdapter
from app.adapters.activities import DemoActivitiesAdapter
from app.adapters.budget import BudgetEngine, BudgetAgent


@pytest.fixture
def test_brief():
    return TripBrief(
        id="trip_bud_1",
        origin="London, UK",
        destination="Kyoto, Japan",
        start_date=date(2027, 4, 10),
        end_date=date(2027, 4, 17),
        travellers_count=2,
        currency=Currency.USD,
        budget=3000.0,
        interests=["culture"],
        pace=TravelPace.BALANCED,
        confirmed_by_user=True,
    )


def test_budget_engine_exact_arithmetic(test_brief):
    import asyncio
    flight_env = asyncio.run(DemoFlightAdapter().search_flights("London", "Kyoto", test_brief.start_date, test_brief.end_date))
    hotel_env = asyncio.run(DemoHotelAdapter().search_hotels("Kyoto", test_brief.start_date, test_brief.end_date))
    act_env = asyncio.run(DemoActivitiesAdapter().search_activities("Kyoto", test_brief.interests))

    flight = flight_env.data[0]
    hotel = hotel_env.data[0]
    acts = act_env.data[:2]

    summary = BudgetEngine.calculate_budget(
        brief=test_brief,
        selected_flight=flight,
        selected_hotel=hotel,
        selected_activities=acts,
        contingency_percent=0.10,
    )

    # Verify exact arithmetic
    expected_subtotal = flight.price + hotel.total_price + sum(a.cost for a in acts)
    expected_contingency = round(expected_subtotal * 0.10, 2)
    expected_total = expected_subtotal + expected_contingency

    assert summary.flight_cost == flight.price
    assert summary.hotel_cost == hotel.total_price
    assert summary.total_estimated_cost == pytest.approx(expected_total, 0.01)
    assert summary.remaining_balance == pytest.approx(test_brief.budget - expected_total, 0.01)
    assert summary.is_within_budget == (summary.remaining_balance >= 0)


def test_budget_agent_trade_offs(test_brief):
    import asyncio
    flight_env = asyncio.run(DemoFlightAdapter().search_flights("London", "Kyoto", test_brief.start_date, test_brief.end_date))
    hotel_env = asyncio.run(DemoHotelAdapter().search_hotels("Kyoto", test_brief.start_date, test_brief.end_date))
    act_env = asyncio.run(DemoActivitiesAdapter().search_activities("Kyoto", test_brief.interests))

    # Low budget to trigger trade-off suggestions
    tight_brief = test_brief.model_copy(update={"budget": 1000.0})

    agent = BudgetAgent()
    res = asyncio.run(agent.execute(
        brief=tight_brief,
        selected_flight=flight_env.data[0],
        flight_options=flight_env.data,
        selected_hotel=hotel_env.data[0],
        hotel_options=hotel_env.data,
        selected_activities=act_env.data,
    ))

    assert res.status == AgentStatus.SUCCESS
    assert not res.data.is_within_budget
    assert len(res.data.trade_off_suggestions) > 0
    assert any("exceed" in s.lower() for s in res.data.trade_off_suggestions)
