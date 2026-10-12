# Provider Strategy and Research Checklist

Do not code against a provider until its official documentation and access terms have been checked.

## Flights
Candidate: Amadeus Self-Service Flight Offers Search. Verify current market coverage, test vs production behavior, booking/price confirmation limitations, fare fields, quotas, and commercial restrictions. Alternative providers may be evaluated if target-market coverage is inadequate.

## Hotels
Hotel inventory APIs commonly require partner/affiliate approval. Do not assume Booking.com has an unrestricted public search API. Evaluate official partner programs or approved providers and record access prerequisites. Build the adapter contract and demo adapter before credentials exist.

## Activities and places
Candidate sources include OpenTripMap and Google Places. Compare coverage, licensing, attribution, quotas, opening-hour accuracy, cost fields, and permitted caching. A places API is not necessarily an activity-ticket inventory API.

## Maps and routing
Candidate: OpenStreetMap ecosystem or a commercial directions provider. Verify terms, attribution, rate limits, and whether travel-time estimates can be used commercially. Never imply an estimated route time is guaranteed.

## Decision record template
- Provider:
- Official docs URL:
- Target market coverage:
- Authentication:
- Approval required:
- Free/test quota:
- Production pricing:
- Commercial/caching terms:
- Fields available:
- Known gaps:
- Decision and rationale:
- Date checked:
