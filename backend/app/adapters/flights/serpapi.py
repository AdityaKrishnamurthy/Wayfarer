import asyncio
import re
from datetime import datetime

import httpx

from ...schemas import AgentResultEnvelope, AgentStatus, Currency, FlightOption, FlightSegment
from ..serpapi import SerpApiSearch, amount
from .base import FlightProvider


class SerpApiFlightAdapter(SerpApiSearch, FlightProvider):
    async def location(self, client, name):
        if re.fullmatch(r"[A-Z]{3}", name.strip()):
            return name.strip()
        payload = await self.fetch(client, engine="google_flights_autocomplete", q=name, exclude_regions="true")
        for item in payload.get("suggestions", []):
            if item.get("type") == "city" and re.fullmatch(r"/[mg]/[\w]+", item.get("id", "")):
                return item["id"]
        raise ValueError("No airport/city match; try an IATA airport code")

    async def search_flights(self, origin, destination, departure_date, return_date=None,
                             travellers=1, currency=Currency.USD):
        try:
            return await asyncio.wait_for(self._search(origin, destination, departure_date, return_date,
                                                       travellers, currency), timeout=40)
        except (httpx.HTTPError, TimeoutError, ValueError, TypeError, KeyError, AttributeError):
            return self.failure("Flight researcher", "SerpApi flight search unavailable; check key, quota and route.")

    async def _search(self, origin, destination, departure_date, return_date, travellers, currency):
        async with self.client() as client:
            dep, arr = await asyncio.gather(self.location(client, origin), self.location(client, destination))
            params = dict(engine="google_flights", departure_id=dep, arrival_id=arr,
                          outbound_date=departure_date.isoformat(), type=1 if return_date else 2,
                          adults=travellers, currency=currency.value)
            if return_date:
                params["return_date"] = return_date.isoformat()
            payload = await self.fetch(client, **params)
        if payload.get("search_parameters", {}).get("currency") != currency.value:
            raise ValueError("Unexpected response currency")
        options = []
        query = f"{origin} to {destination} {departure_date} to {return_date or ''} {travellers} adults {currency.value}"
        warnings = ["Search listings are not bookings. Recheck fare and baggage with the airline.",
                    "Flight times are local airport times; timezone offsets are not supplied."]
        if return_date:
            warnings.append("Round-trip search price; displayed segments describe the outbound leg. Select and verify the return flight on Google Flights.")
        for index, item in enumerate((payload.get("best_flights", []) + payload.get("other_flights", []))[:10]):
            try:
                segments = [FlightSegment(
                    departure_airport=f["departure_airport"]["id"], arrival_airport=f["arrival_airport"]["id"],
                    departure_time=datetime.fromisoformat(f["departure_airport"]["time"]),
                    arrival_time=datetime.fromisoformat(f["arrival_airport"]["time"]), carrier=f["airline"],
                    flight_number=f["flight_number"], duration_minutes=int(amount(f["duration"])),
                ) for f in item["flights"]]
                if not segments or segments[0].departure_time.date() != departure_date:
                    raise ValueError("Wrong departure date")
                identifier = f"serpapi-flight-{index}"
                source = self.source(payload, "flights", query, payload.get("search_metadata", {}).get("id"))
                options.append(FlightOption(
                    id=identifier, airline=segments[0].carrier, flight_number=segments[0].flight_number,
                    departure_airport=segments[0].departure_airport, arrival_airport=segments[-1].arrival_airport,
                    departure_time=segments[0].departure_time, arrival_time=segments[-1].arrival_time,
                    duration_minutes=int(amount(item["total_duration"])), stops=len(segments)-1,
                    price=amount(item["price"]), currency=currency,
                    cabin_class=item["flights"][0].get("travel_class", "Economy"), segments=segments, source=source,
                ))
            except (ValueError, KeyError, TypeError, IndexError, AttributeError):
                warnings.append("Skipped an incomplete or invalid flight listing.")
        if not options:
            raise ValueError("No priced flight listings")
        return AgentResultEnvelope(agent_name="Flight researcher", status=AgentStatus.SUCCESS, data=options,
                                   sources=[o.source for o in options], warnings=list(dict.fromkeys(warnings)))
