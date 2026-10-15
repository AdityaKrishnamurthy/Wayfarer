import asyncio
from datetime import date
from app.schemas import Currency, TravelPace
from app.adapters.flights import DemoFlightAdapter
from app.adapters.hotels import DemoHotelAdapter
from app.adapters.activities import DemoActivitiesAdapter

REGION_SPECIFIC = ["japan", "ryokan", "torii", "zen", "shrine", "bamboo", "onsen", "nippon", "qatar", "imperial"]


def _all_text(items):
    return " ".join(item.model_dump_json() for item in items).lower()


def test_demo_data_is_destination_neutral():
    flights = asyncio.run(DemoFlightAdapter().search_flights("Paris, France", "Rome, Italy", date(2027, 5, 1), date(2027, 5, 5), 2, Currency.EUR))
    hotels = asyncio.run(DemoHotelAdapter().search_hotels("Rome, Italy", date(2027, 5, 1), date(2027, 5, 5), 2, Currency.EUR))
    acts = asyncio.run(DemoActivitiesAdapter().search_activities("Rome, Italy", ["food"], TravelPace.BALANCED, Currency.EUR))
    text = _all_text(flights.data + hotels.data + acts.data)
    for word in REGION_SPECIFIC:
        assert word not in text, word
    assert "rome" in text


def test_demo_flights_never_invent_airport_codes():
    res = asyncio.run(DemoFlightAdapter().search_flights("New York, USA", "Rome, Italy", date(2027, 5, 1), None, 1, Currency.USD))
    for flight in res.data:
        assert flight.departure_airport == "New York"
        assert flight.arrival_airport == "Rome"


def test_demo_round_trip_costs_more_than_one_way():
    one_way = asyncio.run(DemoFlightAdapter().search_flights("Paris", "Rome", date(2027, 5, 1), None, 1, Currency.EUR))
    round_trip = asyncio.run(DemoFlightAdapter().search_flights("Paris", "Rome", date(2027, 5, 1), date(2027, 5, 5), 1, Currency.EUR))
    assert round_trip.data[0].price == 2 * one_way.data[0].price


def test_demo_results_warn_that_prices_are_placeholders():
    res = asyncio.run(DemoHotelAdapter().search_hotels("Rome", date(2027, 5, 1), date(2027, 5, 3), 1, Currency.INR))
    assert any("not quotes or currency conversions" in w for w in res.warnings)
