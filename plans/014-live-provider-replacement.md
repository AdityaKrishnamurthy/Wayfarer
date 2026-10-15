# Plan 014 — Live Provider Replacement and Clickable Provenance

## Goal
Replace the decommissioned Amadeus Self-Service integration with providers a developer can still register for, implement the stubbed OpenTripMap adapter, and make provenance links clickable.

## Context
- Amadeus Self-Service (flights + hotels, plans 005/006) was decommissioned on 17 July 2026. Keys are disabled and registration is closed.
- `OpenTripMapAdapter` (plan 007) was a stub that returned an empty `PARTIAL` envelope even when configured.
- Card footers rendered the provider as plain text; `source.url` was never linked. Demo fixtures pointed at a non-existent `demo.wayfarer.dev` domain.
- Agent status cards fell back to the label `LIVE` when an envelope had no sources.

## Drift check
```powershell
git status --short
Get-ChildItem backend/app/adapters/flights, backend/app/adapters/hotels, backend/app/adapters/activities
```

## Provider decision (approved by user 2026-10-31)
| Domain | Provider | Access | Freshness labelling |
|---|---|---|---|
| Flights | Duffel (`https://api.duffel.com`, `Duffel-Version: v2`) | Free account; test token `duffel_test_…` returns sandbox "Duffel Airways" (ZZ) offers; live search free up to the excess-search ratio | `live` only when the API reports `live_mode: true`; test mode is `demo` |
| Hotels | Hotelbeds APItude Booking API (`/hotel-api/1.0/hotels`) | Free evaluation key, 50 requests/day, test environment | `HOTELBEDS_ENV=test` → `estimated` (real properties, non-contracted evaluation rates); `live` → `live` |
| Hotel geocoding | OpenStreetMap Nominatim (keyless, server-side, cached, identified User-Agent) | Free, low-volume policy | n/a (coordinates only) |
| Activities | OpenTripMap (`geoname` + `radius`) | Free API key | `live`; admission prices are not supplied, so `cost_known=false` |

Rules kept: no FX conversion (no planned provider). Offers priced in a currency other than the trip currency are excluded with a warning, never converted. No silent fallback to demo when a configured provider fails.

Unverified until exercised with real keys: Duffel `GET /places/suggestions?query=` shape; Hotelbeds `geolocation`/`filter.maxHotels` request fields, live base URL `https://api.hotelbeds.com`, and whether `net` is the full-stay amount (treated as full stay, as for a Booking API rate).

## Step groups and commits
1. Record decision — `014: document live provider replacement decision`.
2. Duffel flight adapter replacing Amadeus — `014: add Duffel flight adapter`.
3. Hotelbeds hotel adapter + Nominatim geocoding — `014: add Hotelbeds hotel adapter`.
4. OpenTripMap live activities with unknown-cost handling — `014: implement OpenTripMap activities adapter`.
5. Clickable provenance links, honest demo links, status labels — `014: make provenance links clickable`.
6. Docs and env example — `014: document new provider configuration`.

## Acceptance criteria
- Each adapter is selected only when configured; otherwise the labelled demo adapter runs.
- Provider payloads are validated; malformed items are skipped, not invented.
- Test/sandbox results are never labelled `live`.
- Activities without a supplied price show "Price not listed" and budget lines mark them estimated.
- Source links open in a new tab with `rel="noopener noreferrer"`; demo items show no fake link.
- No secrets reach the frontend or logs.

## Verification
```powershell
cd backend; .\.venv\Scripts\python -m pytest
cd ..\frontend; npm run lint; npm run build
```
Plus a manual run of the app in demo mode.

## Completion record
- Status: Done
- Commits: cad9efb (decision), 0b4d3ef (Duffel), 9e2ae67 (Hotelbeds), aecff54 (OpenTripMap), 1d8cf45 (provenance links), plus the docs commit.
- Verification (2026-10-31): `pytest` 48 passed; `npm run lint` clean; `npm run build` succeeded. Real Nominatim geocoding returned coordinates for Rome and Kyoto. Manual API run in demo mode (Paris to Rome): all agents `success`, freshness `demo`, no fake source URLs, every budget line flagged estimated.
- Not verified: live Duffel, Hotelbeds and OpenTripMap calls (no credentials in this environment); browser click-through (Chrome extension not connected).
- Also fixed: agent status cards fell back to `LIVE` with no sources; hotel cards showed a fabricated `4.5` rating when none was supplied; budget marked demo flight/hotel prices "Confirmed".
