import asyncio
import logging
from datetime import date

import httpx
import pytest

from app.adapters.flights.serpapi import SerpApiFlightAdapter
from app.adapters.hotels.serpapi import SerpApiHotelAdapter
from app.schemas import AgentStatus, Currency, Freshness


def flight():
    return {"price": 163, "total_duration": 125, "flights": [{
        "departure_airport": {"id": "BVA", "time": "2027-01-21 22:10"},
        "arrival_airport": {"id": "FCO", "time": "2027-01-22 00:15"},
        "duration": 125, "airline": "Ryanair", "flight_number": "FR 166",
    }]}


def hotel():
    return {"name": "Example stay", "property_token": "hotel-1", "overall_rating": 4.6,
            "total_rate": {"extracted_after_taxes_fees": 451, "extracted_lowest": 403}}


def search(adapter):
    if isinstance(adapter, SerpApiFlightAdapter):
        return asyncio.run(adapter.search_flights("Paris", "Rome", date(2027, 1, 21),
                                                  date(2027, 1, 25), 2, Currency.EUR))
    return asyncio.run(adapter.search_hotels("Rome", date(2027, 1, 21), date(2027, 1, 25), 2, Currency.EUR))


def adapter(kind, payload, seen=None, status=200):
    def handler(request):
        if seen is not None:
            seen.append(dict(request.url.params))
        if request.url.params["engine"] == "google_flights_autocomplete":
            return httpx.Response(200, json={"suggestions": [{"type": "city", "id": "/m/city"}]})
        return httpx.Response(status, json=payload)
    value = kind(transport=httpx.MockTransport(handler))
    value.api_key = "private-test-key"
    return value


def test_flight_group_fare_dates_and_public_source():
    seen = []
    payload = {"search_parameters": {"currency": "EUR"}, "best_flights": [flight()],
               "search_metadata": {"created_at": "2026-01-01 00:00:00 UTC",
                                   "google_flights_url": "https://www.google.com/travel/flights?tfs=route"}}
    result = search(adapter(SerpApiFlightAdapter, payload, seen))
    assert result.status == AgentStatus.SUCCESS
    assert result.data[0].price == 163  # Group fare must not be multiplied again.
    assert result.data[0].arrival_time.date() == date(2027, 1, 22)
    assert result.data[0].departure_time.tzinfo is None  # Do not invent a timezone.
    assert result.sources[0].freshness == Freshness.CACHED
    assert result.sources[0].url.endswith("tfs=route")
    assert seen[-1]["adults"] == "2" and seen[-1]["return_date"] == "2027-01-25"
    assert any("outbound leg" in warning for warning in result.warnings)
    assert "private-test-key" not in result.model_dump_json()


def test_hotel_uses_tax_inclusive_total_without_multiplying_guests():
    seen = []
    payload = {"search_parameters": {"currency": "EUR"}, "properties": [hotel()]}
    result = search(adapter(SerpApiHotelAdapter, payload, seen))
    assert result.status == AgentStatus.SUCCESS
    assert result.data[0].total_price == 451
    assert result.data[0].price_per_night == 112.75
    assert result.data[0].nights == 4
    assert seen[-1]["adults"] == "2"


def test_hotel_without_total_is_not_estimated_from_nightly_price():
    item = hotel()
    item.pop("total_rate")
    item["rate_per_night"] = {"extracted_lowest": 100}
    result = search(adapter(SerpApiHotelAdapter, {"search_parameters": {"currency": "EUR"}, "properties": [item]}))
    assert result.status == AgentStatus.FAILED and not result.data


@pytest.mark.parametrize("kind", [SerpApiFlightAdapter, SerpApiHotelAdapter])
@pytest.mark.parametrize("status", [401, 429])
def test_auth_and_quota_fail_without_demo_or_secret_echo(kind, status):
    result = search(adapter(kind, {"error": "api_key=private-test-key"}, status=status))
    assert result.status == AgentStatus.FAILED and not result.data
    assert "private-test-key" not in result.model_dump_json()


@pytest.mark.parametrize("kind", [SerpApiFlightAdapter, SerpApiHotelAdapter])
def test_body_errors_and_wrong_currency_fail(kind):
    result = search(adapter(kind, {"error": "Invalid api_key=private-test-key"}))
    assert result.status == AgentStatus.FAILED
    payload = {"search_parameters": {"currency": "USD"}, "best_flights": [flight()], "properties": [hotel()]}
    assert search(adapter(kind, payload)).status == AgentStatus.FAILED


def test_skips_invalid_flight_and_keeps_valid_listing():
    result = search(adapter(SerpApiFlightAdapter, {"search_parameters": {"currency": "EUR"},
                                                "best_flights": [{**flight(), "price": -1}, flight()]}))
    assert result.status == AgentStatus.SUCCESS and len(result.data) == 1


def test_untrusted_source_url_is_replaced():
    result = search(adapter(SerpApiHotelAdapter, {"search_parameters": {"currency": "EUR"}, "properties": [hotel()],
                                               "search_metadata": {"google_hotels_url": "https://evil.example/?api_key=private-test-key"}}))
    assert result.sources[0].url.startswith("https://www.google.com/travel/hotels?")
    assert "private-test-key" not in result.model_dump_json()


def test_http_client_logs_redact_api_keys(caplog):
    with caplog.at_level(logging.INFO, logger="httpx"):
        search(adapter(SerpApiHotelAdapter, {"error": "unavailable"}))
    assert "private-test-key" not in caplog.text
    assert "api_key=REDACTED" in caplog.text


def test_configured_serpapi_selected_by_default(monkeypatch):
    from app.adapters.flights.agent import FlightAgent
    from app.adapters.hotels.agent import HotelAgent
    monkeypatch.setenv("SERPAPI_API_KEY", "configured-test-key")
    assert isinstance(FlightAgent().provider, SerpApiFlightAdapter)
    assert isinstance(HotelAgent().provider, SerpApiHotelAdapter)
