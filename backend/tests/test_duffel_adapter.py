import asyncio
import json
from datetime import date
import httpx
from app.schemas import Currency, Freshness, AgentStatus
from app.adapters.flights import DuffelFlightAdapter
from app.adapters.flights.duffel import parse_iso_duration


def _segment(origin, destination, dep, arr, number="1234"):
    return {
        "origin": {"iata_code": origin},
        "destination": {"iata_code": destination},
        "departing_at": dep,
        "arriving_at": arr,
        "duration": "PT07H05M",
        "marketing_carrier": {"name": "British Airways", "iata_code": "BA"},
        "marketing_carrier_flight_number": number,
    }


def _offer(offer_id, amount, currency="USD", segments=None):
    return {
        "id": offer_id,
        "total_amount": amount,
        "total_currency": currency,
        "owner": {"name": "British Airways", "iata_code": "BA"},
        "slices": [
            {
                "duration": "PT07H05M",
                "segments": segments or [_segment("LHR", "JFK", "2027-04-10T09:00:00", "2027-04-10T12:05:00")],
            }
        ],
    }


def _handler(live_mode, offers, seen):
    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path == "/places/suggestions":
            query = request.url.params["query"]
            code = {"London": "LON", "New York": "NYC"}.get(query)
            data = [{"type": "city", "iata_code": code}] if code else []
            return httpx.Response(200, json={"data": data})
        if request.url.path == "/air/offer_requests":
            return httpx.Response(201, json={"data": {"id": "orq_1", "live_mode": live_mode, "offers": offers}})
        return httpx.Response(404)
    return handle


def _adapter(handler):
    adapter = DuffelFlightAdapter(transport=httpx.MockTransport(handler))
    adapter.access_token = "duffel_test_fake"
    return adapter


def _search(adapter, currency=Currency.USD):
    return asyncio.run(adapter.search_flights(
        origin="London, UK",
        destination="New York, USA",
        departure_date=date(2027, 4, 10),
        return_date=date(2027, 4, 20),
        travellers=2,
        currency=currency,
    ))


def test_parse_iso_duration():
    assert parse_iso_duration("PT02H26M") == 146
    assert parse_iso_duration("P1DT2H") == 1560
    assert parse_iso_duration(None) == 0


def test_duffel_live_offers_are_normalized_and_sorted():
    seen = []
    offers = [_offer("off_b", "900.00"), _offer("off_a", "650.50")]
    res = _search(_adapter(_handler(True, offers, seen)))

    assert res.status == AgentStatus.SUCCESS
    assert [o.price for o in res.data] == [650.50, 900.00]
    first = res.data[0]
    assert first.source.freshness == Freshness.LIVE
    assert first.source.provider == "Duffel"
    assert first.source.url.startswith("https://www.google.com/travel/flights")
    assert first.flight_number == "BA1234"
    assert first.departure_airport == "LHR"

    offer_request = next(r for r in seen if r.url.path == "/air/offer_requests")
    body = json.loads(offer_request.content)["data"]
    assert [s["origin"] for s in body["slices"]] == ["LON", "NYC"]
    assert len(body["passengers"]) == 2
    assert offer_request.headers["Duffel-Version"] == "v2"
    assert offer_request.headers["Authorization"] == "Bearer duffel_test_fake"


def test_duffel_test_mode_is_never_labelled_live():
    res = _search(_adapter(_handler(False, [_offer("off_a", "100.00")], [])))
    assert res.data[0].source.freshness == Freshness.DEMO
    assert res.data[0].source.url is None
    assert any("test mode" in w for w in res.warnings)


def test_duffel_excludes_other_currencies_without_converting():
    offers = [_offer("off_a", "500.00", "GBP"), _offer("off_b", "700.00", "USD")]
    res = _search(_adapter(_handler(True, offers, [])))
    assert [o.id for o in res.data] == ["duf_off_b"]
    assert any("GBP" in w for w in res.warnings)


def test_duffel_skips_malformed_offers():
    broken = {"id": "off_x", "total_amount": "10.00", "total_currency": "USD", "slices": []}
    res = _search(_adapter(_handler(True, [broken, _offer("off_ok", "300.00")], [])))
    assert [o.id for o in res.data] == ["duf_off_ok"]


def test_duffel_unresolvable_place_fails_cleanly():
    adapter = _adapter(_handler(True, [], []))
    res = asyncio.run(adapter.search_flights(
        origin="Atlantis",
        destination="NYC",
        departure_date=date(2027, 4, 10),
        return_date=None,
    ))
    assert res.status == AgentStatus.FAILED
    assert res.data == []
    assert "Atlantis" in res.warnings[0]


def test_duffel_http_error_returns_failed_envelope():
    def handler(request):
        if request.url.path == "/air/offer_requests":
            return httpx.Response(422, json={"errors": [{"message": "departure_date must be in the future"}]})
        return httpx.Response(200, json={"data": [{"type": "city", "iata_code": "LON"}]})
    res = _search(_adapter(handler))
    assert res.status == AgentStatus.FAILED
    assert "422" in res.error.message
    assert res.data == []
