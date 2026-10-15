import asyncio
from datetime import date
from unittest.mock import AsyncMock

import pytest

from app.adapters.activities import ActivitiesAgent, DemoActivitiesAdapter, OpenTripMapAdapter
from app.adapters.flights import DemoFlightAdapter, DuffelFlightAdapter, FlightAgent
from app.adapters.hotels import DemoHotelAdapter, HotelAgent, HotelbedsHotelAdapter
from app.db import TripRepository
from app.schemas import Currency, Freshness, TravelPace, TripBrief
from app.services import provider_cache


@pytest.fixture
def brief():
    return TripBrief(
        id="cache-test", origin="London", destination="Tokyo",
        start_date=date(2027, 4, 10), end_date=date(2027, 4, 18),
        travellers_count=2, budget=5000, currency=Currency.USD,
        pace=TravelPace.BALANCED, interests=["history"],
        confirmed_by_user=True,
    )


@pytest.fixture
def cache_db(monkeypatch, tmp_path):
    repo = TripRepository(tmp_path / "cache.db")
    monkeypatch.setattr(provider_cache, "get_trip_repository", lambda: repo)
    return repo


@pytest.mark.parametrize(("adapter", "demo", "agent", "method"), [
    (DuffelFlightAdapter, DemoFlightAdapter, FlightAgent, "search_flights"),
    (HotelbedsHotelAdapter, DemoHotelAdapter, HotelAgent, "search_hotels"),
    (OpenTripMapAdapter, DemoActivitiesAdapter, ActivitiesAgent, "search_activities"),
])
def test_repeat_returns_cached_sources_without_provider_call(
    brief, cache_db, monkeypatch, adapter, demo, agent, method,
):
    provider = adapter()
    monkeypatch.setattr(provider, "is_configured", lambda: True)

    async def provider_reply(**parameters):
        envelope = await getattr(demo(), method)(**parameters)
        for source in [*envelope.sources, *(item.source for item in envelope.data or [])]:
            source.freshness = Freshness.LIVE
        return envelope

    search = AsyncMock(side_effect=provider_reply)
    monkeypatch.setattr(provider, method, search)
    planner = agent(provider=provider)

    first = asyncio.run(planner.execute(brief))
    second = asyncio.run(planner.execute(brief.model_copy(update={"destination": " tokyo "})))
    assert search.await_count == 1
    assert first.data and second.data
    assert all(item.source.freshness == Freshness.LIVE for item in first.data)
    assert all(item.source.freshness == Freshness.CACHED for item in second.data)
    assert all(source.freshness == Freshness.CACHED for source in second.sources)
    assert [source.retrieved_at for source in first.sources] == [source.retrieved_at for source in second.sources]
