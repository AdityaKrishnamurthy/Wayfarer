import pytest
from datetime import date
from app.schemas import TripBrief, Currency, TravelPace, Freshness, AgentStatus, ActivityOption, ProviderSource
from app.adapters.activities import DemoActivitiesAdapter, OpenTripMapAdapter, ActivitiesAgent


@pytest.fixture
def culinary_brief():
    return TripBrief(
        id="trip_test_789",
        origin="London, UK",
        destination="Kyoto, Japan",
        start_date=date(2027, 4, 10),
        end_date=date(2027, 4, 17),
        travellers_count=2,
        currency=Currency.USD,
        budget=4000.0,
        interests=["food", "culinary"],
        pace=TravelPace.BALANCED,
        hard_constraints=[],
        soft_preferences=[],
        confirmed_by_user=True,
    )


def test_demo_activities_adapter():
    adapter = DemoActivitiesAdapter()
    import asyncio
    res = asyncio.run(adapter.search_activities(
        destination="Kyoto",
        interests=["history", "culture"],
        pace=TravelPace.BALANCED,
        currency=Currency.USD,
    ))
    assert res.status == AgentStatus.SUCCESS
    assert len(res.data) >= 3
    for act in res.data:
        assert act.source.freshness == Freshness.DEMO
        assert act.title is not None
        assert act.estimated_duration_minutes > 0


def test_activities_agent_ranking(culinary_brief):
    agent = ActivitiesAgent(provider=DemoActivitiesAdapter())
    import asyncio
    res = asyncio.run(agent.execute(culinary_brief))
    assert res.status == AgentStatus.SUCCESS
    assert len(res.data) >= 3
    # Top activity should match culinary / food interest
    top_act = res.data[0]
    assert "culinary" in top_act.category or any("food" in t or "culinary" in t for t in top_act.tags)


def test_activities_agent_deduplication():
    class DuplicateActivitiesAdapter(DemoActivitiesAdapter):
        async def search_activities(self, *args, **kwargs):
            env = await super().search_activities(*args, **kwargs)
            # Duplicate the first item
            env.data.append(env.data[0])
            return env

    agent = ActivitiesAgent(provider=DuplicateActivitiesAdapter())
    import asyncio
    brief = TripBrief(
        id="trip_dup",
        origin="London",
        destination="Kyoto",
        start_date=date(2027, 4, 10),
        end_date=date(2027, 4, 17),
        travellers_count=1,
        currency=Currency.USD,
        budget=2000.0,
        interests=[],
        pace=TravelPace.BALANCED,
        confirmed_by_user=True,
    )
    res = asyncio.run(agent.execute(brief))
    titles = [a.title.lower() for a in res.data]
    assert len(titles) == len(set(titles))


def test_opentripmap_unconfigured_safety():
    adapter = OpenTripMapAdapter()
    adapter.api_key = None
    import asyncio
    res = asyncio.run(adapter.search_activities(
        destination="Kyoto",
        interests=["culture"],
    ))
    assert res.status == AgentStatus.SKIPPED
    assert res.data == []
    assert res.error is not None
