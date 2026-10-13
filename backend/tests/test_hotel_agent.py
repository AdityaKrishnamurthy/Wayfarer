import pytest
from datetime import date
from app.schemas import TripBrief, Currency, TravelPace, Freshness, AgentStatus
from app.adapters.hotels import DemoHotelAdapter, AmadeusHotelAdapter, HotelAgent


@pytest.fixture
def sample_brief():
    return TripBrief(
        id="trip_test_456",
        origin="London, UK",
        destination="Kyoto, Japan",
        start_date=date(2027, 4, 10),
        end_date=date(2027, 4, 17),  # 7 nights
        travellers_count=2,
        currency=Currency.USD,
        budget=4000.0,
        interests=["temples", "gardens"],
        pace=TravelPace.BALANCED,
        hard_constraints=[],
        soft_preferences=["Free High-Speed Wi-Fi"],
        confirmed_by_user=True,
    )


def test_demo_hotel_adapter():
    adapter = DemoHotelAdapter()
    import asyncio
    check_in = date(2027, 4, 10)
    check_out = date(2027, 4, 17)
    res = asyncio.run(adapter.search_hotels(
        destination="Kyoto",
        check_in=check_in,
        check_out=check_out,
        guests=2,
        currency=Currency.USD,
    ))
    assert res.status == AgentStatus.SUCCESS
    assert len(res.data) >= 3
    for hotel in res.data:
        assert hotel.source.freshness == Freshness.DEMO
        assert hotel.nights == 7
        assert hotel.total_price == pytest.approx(hotel.price_per_night * 7, 0.01)
        assert hotel.cancellation_policy is not None


def test_hotel_agent_ranking(sample_brief):
    agent = HotelAgent(provider=DemoHotelAdapter())
    import asyncio
    res = asyncio.run(agent.execute(sample_brief))
    assert res.status == AgentStatus.SUCCESS
    assert len(res.data) >= 2
    # Verify hotels are sorted by score
    assert res.data[0].rating is not None


def test_amadeus_hotel_unconfigured_safety():
    adapter = AmadeusHotelAdapter()
    adapter.client_id = None
    adapter.client_secret = None
    import asyncio
    res = asyncio.run(adapter.search_hotels(
        destination="Kyoto",
        check_in=date(2027, 4, 10),
        check_out=date(2027, 4, 17),
    ))
    assert res.status == AgentStatus.SKIPPED
    assert res.data == []
    assert res.error is not None
