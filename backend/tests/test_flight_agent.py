import pytest
from datetime import date
from app.schemas import TripBrief, Currency, TravelPace, Freshness, AgentStatus
from app.adapters.flights import DemoFlightAdapter, AmadeusFlightAdapter, FlightAgent


@pytest.fixture
def sample_brief():
    return TripBrief(
        id="trip_test_123",
        origin="London, UK",
        destination="Kyoto, Japan",
        start_date=date(2027, 4, 10),
        end_date=date(2027, 4, 20),
        travellers_count=2,
        currency=Currency.USD,
        budget=4000.0,
        interests=["temples", "gardens"],
        pace=TravelPace.BALANCED,
        hard_constraints=["non-stop flights preferred"],
        soft_preferences=[],
        confirmed_by_user=True,
    )


def test_demo_flight_adapter():
    adapter = DemoFlightAdapter()
    import asyncio
    res = asyncio.run(adapter.search_flights(
        origin="London",
        destination="Tokyo",
        departure_date=date(2027, 4, 10),
        return_date=date(2027, 4, 20),
        travellers=2,
        currency=Currency.USD,
    ))
    assert res.status == AgentStatus.SUCCESS
    assert len(res.data) >= 2
    for flight in res.data:
        assert flight.source.freshness == Freshness.DEMO
        assert flight.price > 0
        assert flight.airline is not None


def test_flight_agent_ranking(sample_brief):
    agent = FlightAgent(provider=DemoFlightAdapter())
    import asyncio
    res = asyncio.run(agent.execute(sample_brief))
    assert res.status == AgentStatus.SUCCESS
    assert len(res.data) >= 2
    # First option should be direct flight due to 'non-stop flights preferred' constraint
    first = res.data[0]
    assert first.stops == 0


def test_amadeus_adapter_unconfigured_safety():
    adapter = AmadeusFlightAdapter()
    adapter.client_id = None
    adapter.client_secret = None
    import asyncio
    res = asyncio.run(adapter.search_flights(
        origin="LHR",
        destination="HND",
        departure_date=date(2027, 4, 10),
        return_date=None,
    ))
    # Must return SKIPPED or FAILED with clean error, never invented flights
    assert res.status == AgentStatus.SKIPPED
    assert res.data == []
    assert res.error is not None
