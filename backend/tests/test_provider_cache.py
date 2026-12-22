import asyncio
from datetime import date
from unittest.mock import AsyncMock

import pytest

from app.adapters.activities import ActivitiesAgent, DemoActivitiesAdapter, OpenTripMapAdapter
from app.adapters.flights import DemoFlightAdapter, DuffelFlightAdapter, FlightAgent
from app.adapters.hotels import DemoHotelAdapter, HotelAgent, HotelbedsHotelAdapter
from app.adapters.flights.serpapi import SerpApiFlightAdapter
from app.adapters.hotels.serpapi import SerpApiHotelAdapter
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
    (SerpApiFlightAdapter, DemoFlightAdapter, FlightAgent, "search_flights"),
    (SerpApiHotelAdapter, DemoHotelAdapter, HotelAgent, "search_hotels"),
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

    refreshed = asyncio.run(planner.execute(brief, force_refresh=True))
    assert search.await_count == 2
    assert all(item.source.freshness == Freshness.LIVE for item in refreshed.data)
    cached_again = asyncio.run(planner.execute(brief))
    assert search.await_count == 2
    assert [source.retrieved_at for source in cached_again.sources] == [
        source.retrieved_at for source in refreshed.sources
    ]


def test_force_refresh_reaches_orchestrator(brief, monkeypatch):
    from fastapi.testclient import TestClient
    from app import orchestration
    from app.main import app
    from app.schemas import TripPlan

    class Orchestrator:
        run = AsyncMock(return_value=TripPlan(trip_id="cache-test", brief=brief))

    monkeypatch.setattr(orchestration, "get_orchestrator", Orchestrator)
    response = TestClient(app).post("/api/v1/trips/cache-test/run?force_refresh=true")
    assert response.status_code == 200
    Orchestrator.run.assert_awaited_once_with("cache-test", force_refresh=True)


def test_readiness_reports_provider_cache_counts(monkeypatch):
    from collections import Counter
    from fastapi.testclient import TestClient
    from app.main import app

    monkeypatch.setattr(provider_cache, "_cache_lookups", Counter(hits=3, misses=1))
    response = TestClient(app).get("/health/readiness")
    assert response.status_code == 200
    assert response.json()["provider_cache"] == {
        "hits": 3, "misses": 1, "hit_rate": 0.75, "quota_calls_saved": 3,
    }


def test_persistent_cache_expires_at_ttl_boundary(cache_db, monkeypatch):
    from app.db import repository

    monkeypatch.setattr(repository, "time", lambda: 100.0)
    cache_db.save_provider_response("duffel", "key", '{"offers":[]}', 10)
    second = TripRepository(cache_db.db_path)
    monkeypatch.setattr(repository, "time", lambda: 109.0)
    assert second.get_provider_response("duffel", "key", 10) == '{"offers":[]}'
    monkeypatch.setattr(repository, "time", lambda: 110.0)
    assert second.get_provider_response("duffel", "key", 10) is None


def test_request_key_preserves_date_currency_and_provider_mode():
    key = provider_cache.request_hash(mode="test", destination="Kyoto", currency="USD", travellers=2)
    assert key == provider_cache.request_hash(travellers=2, currency="usd", destination="  kyoto ", mode="test")
    assert key != provider_cache.request_hash(mode="live", destination="Kyoto", currency="USD", travellers=2)
    assert key != provider_cache.request_hash(mode="test", destination="Kyoto", currency="JPY", travellers=2)
    assert provider_cache.request_hash(date=date(2027, 4, 10)) != provider_cache.request_hash(date=date(2027, 4, 11))
