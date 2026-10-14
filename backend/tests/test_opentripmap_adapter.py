import asyncio
from datetime import date
import httpx
from app.schemas import (
    Currency, Freshness, AgentStatus, TravelPace, TripBrief, ProviderSource,
    ActivityOption, FlightOption, HotelOption,
)
from app.adapters.activities import OpenTripMapAdapter
from app.adapters.budget.engine import BudgetEngine

PLACES = [
    {"xid": "N1", "name": "Colosseum", "kinds": "historic,architecture,interesting_places", "osm": "way/12345", "rate": 7},
    {"xid": "W2", "name": "Trattoria Da Enzo", "kinds": "foods,restaurants", "wikidata": "Q999"},
    {"xid": "N3", "name": "", "kinds": "historic"},
    {"name": "No Id Place", "kinds": "historic"},
]


def _adapter(seen=None, geo_status="OK", places=PLACES):
    def handle(request):
        if seen is not None:
            seen.append(request)
        if request.url.path.endswith("/geoname"):
            return httpx.Response(200, json={"status": geo_status, "lat": 41.89, "lon": 12.49} if geo_status == "OK" else {"status": geo_status})
        if request.url.path.endswith("/radius"):
            return httpx.Response(200, json=places)
        return httpx.Response(404)
    adapter = OpenTripMapAdapter(transport=httpx.MockTransport(handle))
    adapter.api_key = "otm-test-key"
    return adapter


def _search(adapter, interests=("food", "history")):
    return asyncio.run(adapter.search_activities(
        destination="Rome, Italy", interests=list(interests), pace=TravelPace.BALANCED, currency=Currency.EUR,
    ))


def test_opentripmap_normalizes_places_without_inventing_prices():
    seen = []
    res = _search(_adapter(seen))
    assert res.status == AgentStatus.SUCCESS
    assert [a.title for a in res.data] == ["Colosseum", "Trattoria Da Enzo"]
    colosseum, trattoria = res.data
    assert colosseum.cost_known is False and colosseum.cost == 0.0
    assert colosseum.category == "history"
    assert trattoria.category == "culinary"
    assert colosseum.source.freshness == Freshness.LIVE
    assert colosseum.source.url == "https://www.openstreetmap.org/way/12345"
    assert trattoria.source.url == "https://www.wikidata.org/wiki/Q999"
    radius = next(r for r in seen if r.url.path.endswith("/radius"))
    assert radius.url.params["kinds"] == "foods,historic"


def test_opentripmap_unknown_city_fails_cleanly():
    res = _search(_adapter(geo_status="NOT_FOUND"))
    assert res.status == AgentStatus.FAILED
    assert res.data == []


def test_opentripmap_default_kinds_when_no_interest_matches():
    seen = []
    _search(_adapter(seen), interests=["zzz"])
    radius = next(r for r in seen if r.url.path.endswith("/radius"))
    assert radius.url.params["kinds"] == "interesting_places"


def test_budget_marks_non_live_and_unpriced_items_estimated():
    brief = TripBrief(
        id="t1", origin="Paris", destination="Rome", start_date=date(2027, 5, 1), end_date=date(2027, 5, 5),
        travellers_count=2, currency=Currency.EUR, budget=2000.0, interests=[], hard_constraints=[],
        soft_preferences=[], confirmed_by_user=True,
    )
    from datetime import datetime
    demo = ProviderSource(provider="Demo", freshness=Freshness.DEMO)
    live = ProviderSource(provider="OpenTripMap", freshness=Freshness.LIVE)
    flight = FlightOption(
        id="f", airline="X", flight_number="X1", departure_airport="CDG", arrival_airport="FCO",
        departure_time=datetime(2027, 5, 1, 8), arrival_time=datetime(2027, 5, 1, 10), duration_minutes=120,
        price=200.0, currency=Currency.EUR, source=demo,
    )
    hotel = HotelOption(id="h", name="H", location="Rome", price_per_night=100, nights=4, total_price=400,
                        currency=Currency.EUR, source=live)
    act = ActivityOption(id="a", title="Colosseum", description="", location="Rome", category="history",
                         cost=0.0, cost_known=False, currency=Currency.EUR, source=live)
    summary = BudgetEngine.calculate_budget(brief, flight, hotel, [act])
    by_cat = {i.category: i for i in summary.items}
    assert by_cat["flights"].is_estimated is True
    assert by_cat["accommodation"].is_estimated is False
    assert by_cat["activities"].is_estimated is True
    assert "not listed" in by_cat["activities"].description
