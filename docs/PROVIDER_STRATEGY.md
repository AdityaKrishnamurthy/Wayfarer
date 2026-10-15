# Provider Strategy and Research Checklist

Do not code against a provider until its official documentation and access terms have been checked.

## Flights
Amadeus Self-Service was decommissioned on 17 July 2026 (keys disabled, registration closed). Replaced by Duffel in plan 014; see the decision records below.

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

## Decision records (plan 014, checked 2026-10-31)

### Duffel — flights
- Official docs URL: https://duffel.com/docs/api/v2/offer-requests/create-offer-request
- Authentication: `Authorization: Bearer <token>`, `Duffel-Version: v2`
- Approval required: free account at https://app.duffel.com/join; test token (`duffel_test_…`) immediately
- Free/test quota: test mode returns only the sandbox airline "Duffel Airways" (ZZ) with unrealistic schedules and prices; live search is free up to a 1500:1 search-to-book ratio, then $0.005 per excess search
- Production pricing: $3 per order plus fees (Wayfarer creates no orders)
- Fields available: offers with total amount/currency, owner airline, slices, segments, durations
- Known gaps: `total_currency` follows the organisation billing currency; no FX in Wayfarer, so other currencies are excluded with a warning. `/places/suggestions` response shape unverified until exercised with a real token.
- Decision: selected. Freshness is `live` only when the API reports `live_mode: true`.

### Hotelbeds APItude Booking API — hotels
- Official docs URL: https://developer.hotelbeds.com/documentation/hotels/booking-api/
- Authentication: `Api-key` header plus `X-Signature` = SHA-256 hex of apiKey + secret + Unix seconds
- Approval required: free registration at https://developer.hotelbeds.com/register/ gives an evaluation key; live requires certification
- Free/test quota: 50 requests/day (HTTP 403 when exceeded), test endpoint `https://api.test.hotelbeds.com`
- Fields available: hotel code, name, category, zone/destination, rooms, rates (net/sellingRate, board, cancellation policies)
- Known gaps: `geolocation`/`filter.maxHotels` request fields, live base URL, and full-stay semantics of `net` not confirmed from docs (API reference renders client-side). Currency set by account; mismatches excluded.
- Decision: selected. Evaluation results are labelled `estimated`; `HOTELBEDS_ENV=live` labels `live`.

### OpenStreetMap Nominatim — hotel geocoding
- Keyless; usage policy requires identifying User-Agent and low volume. Results cached in-process.

### OpenTripMap — activities
- Endpoints: `/0.1/en/places/geoname`, `/0.1/en/places/radius`; free API key
- Known gaps: no admission prices or opening hours. Wayfarer sets `cost_known=false` and shows "Price not listed"; budget lines are estimated.
