import httpx

from ...schemas import AgentResultEnvelope, AgentStatus, Currency, HotelOption
from ..serpapi import SerpApiSearch, amount
from .base import HotelProvider


class SerpApiHotelAdapter(SerpApiSearch, HotelProvider):
    async def search_hotels(self, destination, check_in, check_out, guests=1, currency=Currency.USD):
        try:
            nights = (check_out - check_in).days
            if nights < 1:
                raise ValueError("Overnight stay required")
            async with self.client() as client:
                payload = await self.fetch(client, engine="google_hotels", q=f"Hotels in {destination}",
                                           check_in_date=check_in.isoformat(), check_out_date=check_out.isoformat(),
                                           adults=guests, currency=currency.value)
            if payload.get("search_parameters", {}).get("currency") != currency.value:
                raise ValueError("Unexpected response currency")
            options = []
            warnings = ["Search listings are not reservations. Confirm room occupancy, availability, taxes and final price with the hotel."]
            query = f"{destination} {check_in} to {check_out} {guests} adults {currency.value}"
            for item in payload.get("properties", [])[:10]:
                try:
                    rate = item["total_rate"]
                    inclusive = rate.get("extracted_after_taxes_fees")
                    total = amount(inclusive if inclusive is not None else rate.get("extracted_lowest"))
                    if inclusive is None:
                        warnings.append("Some hotel totals do not confirm tax/fee inclusion; verify final charges.")
                    identifier = item["property_token"]
                    source = self.source(payload, "hotels", f"{item['name']} {query}", identifier)
                    options.append(HotelOption(
                        id=f"serpapi-hotel-{identifier}", name=item["name"], location=destination,
                        rating=item.get("overall_rating"), price_per_night=round(total/nights, 2), nights=nights,
                        total_price=total, currency=currency, amenities=item.get("amenities", []), source=source,
                    ))
                except (ValueError, KeyError, TypeError, AttributeError):
                    warnings.append("Skipped a hotel without a valid total stay price or details.")
            if not options:
                raise ValueError("No total stay prices")
            return AgentResultEnvelope(agent_name="Stay researcher", status=AgentStatus.SUCCESS, data=options,
                                       sources=[o.source for o in options], warnings=list(dict.fromkeys(warnings)))
        except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError):
            return self.failure("Stay researcher", "SerpApi hotel search unavailable; check key, quota and dates.")
