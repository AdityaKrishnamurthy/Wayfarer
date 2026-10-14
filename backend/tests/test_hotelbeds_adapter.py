import asyncio
import hashlib
import json
from datetime import date
from unittest.mock import patch
import httpx
from app.schemas import Currency, Freshness, AgentStatus
from app.adapters.hotels import HotelbedsHotelAdapter
from app.services import geocoding


def _hotel(code, name, net, currency="EUR", selling=None, rate_class="NOR", policies=None):
    rate = {"rateKey": f"key-{code}", "net": net, "rateClass": rate_class, "boardName": "BED AND BREAKFAST", "rooms": 1, "adults": 2}
    if selling:
        rate["sellingRate"] = selling
    if policies is not None:
        rate["cancellationPolicies"] = policies
    return {
        "code": code,
        "name": name,
        "categoryName": "4 STARS",
        "destinationName": "Rome",
        "zoneName": "Centro Storico",
        "currency": currency,
        "rooms": [{"code": "DBL.ST", "name": "Double", "rates": [rate]}],
    }


def _geocoder():
    def handle(request):
        if request.url.params["q"].startswith("Atlantis"):
            return httpx.Response(200, json=[])
        return httpx.Response(200, json=[{"lat": "41.89", "lon": "12.49"}])
    return httpx.MockTransport(handle)


def _adapter(hotels, seen=None, status=200, env="test"):
    def handle(request):
        if seen is not None:
            seen.append(request)
        return httpx.Response(status, json={"hotels": {"hotels": hotels, "total": len(hotels)}})
    adapter = HotelbedsHotelAdapter(transport=httpx.MockTransport(handle), geocoder_transport=_geocoder())
    adapter.api_key = "hb-key"
    adapter.secret = "hb-secret"
    adapter.environment = env
    return adapter


def _search(adapter, destination="Rome, Italy", currency=Currency.EUR):
    geocoding._cache.clear()
    return asyncio.run(adapter.search_hotels(
        destination=destination,
        check_in=date(2027, 5, 1),
        check_out=date(2027, 5, 5),
        guests=2,
        currency=currency,
    ))


def test_hotelbeds_request_shape_and_signature():
    seen = []
    with patch("app.adapters.hotels.hotelbeds.time.time", return_value=1700000000):
        _search(_adapter([_hotel(1, "Hotel Uno", "400.00")], seen))
    req = seen[0]
    assert str(req.url) == "https://api.test.hotelbeds.com/hotel-api/1.0/hotels"
    assert req.headers["Api-key"] == "hb-key"
    assert req.headers["X-Signature"] == hashlib.sha256(b"hb-keyhb-secret1700000000").hexdigest()
    body = json.loads(req.content)
    assert body["stay"] == {"checkIn": "2027-05-01", "checkOut": "2027-05-05"}
    assert body["occupancies"] == [{"rooms": 1, "adults": 2, "children": 0}]
    assert body["geolocation"]["latitude"] == 41.89


def test_hotelbeds_evaluation_results_are_estimated_with_stay_totals():
    res = _search(_adapter([_hotel(1, "Hotel Uno", "400.00", selling="440.00")]))
    assert res.status == AgentStatus.SUCCESS
    hotel = res.data[0]
    assert hotel.total_price == 440.00
    assert hotel.nights == 4
    assert hotel.price_per_night == 110.00
    assert hotel.rating == 4.0
    assert hotel.location == "Centro Storico, Rome"
    assert hotel.source.freshness == Freshness.ESTIMATED
    assert hotel.source.url.startswith("https://www.google.com/maps/search/")
    assert any("evaluation" in w for w in res.warnings)


def test_hotelbeds_live_environment_is_labelled_live():
    res = _search(_adapter([_hotel(1, "Hotel Uno", "400.00")], env="live"))
    assert res.data[0].source.freshness == Freshness.LIVE


def test_hotelbeds_cancellation_only_when_supplied():
    hotels = [
        _hotel(1, "No Policy", "300.00"),
        _hotel(2, "Non Refundable", "310.00", rate_class="NRF"),
        _hotel(3, "Fee Policy", "320.00", policies=[{"amount": "50.00", "from": "2027-04-28T23:59:00+02:00"}]),
    ]
    res = _search(_adapter(hotels))
    by_name = {h.name: h.cancellation_policy for h in res.data}
    assert by_name["No Policy"] is None
    assert by_name["Non Refundable"] == "Non-refundable rate"
    assert by_name["Fee Policy"].startswith("Cancellation fee EUR 50.00")


def test_hotelbeds_excludes_other_currencies():
    res = _search(_adapter([_hotel(1, "Dollar Inn", "400.00", currency="USD"), _hotel(2, "Euro Inn", "380.00")]))
    assert [h.name for h in res.data] == ["Euro Inn"]
    assert any("USD" in w for w in res.warnings)


def test_hotelbeds_quota_exhaustion_fails_cleanly():
    res = _search(_adapter([], status=403))
    assert res.status == AgentStatus.FAILED
    assert res.data == []
    assert "quota" in res.warnings[0]


def test_hotelbeds_ungeocodable_destination_fails_without_searching():
    seen = []
    res = _search(_adapter([_hotel(1, "x", "1.00")], seen), destination="Atlantis")
    assert res.status == AgentStatus.FAILED
    assert seen == []
