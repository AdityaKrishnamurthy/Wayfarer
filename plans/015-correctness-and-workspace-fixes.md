# Plan 015 — Correctness and Workspace Fixes

## Goal
Fix defects found in a post-014 review so that budgets, selections, edits, demo data and timestamps are trustworthy, and add trip deletion to the UI.

## Drift check
```powershell
git status --short
git log --oneline -3
```

## Defects addressed
1. Selecting a different flight or hotel only changed browser state: not persisted, and budget/itinerary were not recalculated.
2. Editing a brief kept `confirmed_by_user` and stale research results. In the UI, "Edit brief" did not load the trip's values and created a duplicate trip on submit.
3. Re-running research kept results from earlier runs when an agent now failed.
4. Research agents were cut off after 12 s, shorter than a live Duffel search (supplier timeout 20 s).
5. Demo fixtures were Japan-themed for every destination (ryokan, torii gates, Japan Airlines) and invented airport codes from the first three letters of a city.
6. Demo prices were scaled by hard-coded pseudo exchange rates duplicated in three adapters.
7. Trips could be created with dates in the past.
8. Theme preference read/write to `localStorage` could throw and blank the app where storage is blocked.
9. Itinerary slots carried invented fixed costs (25 and 15 in any currency).
10. Timestamps used deprecated naive `datetime.utcnow()`; browsers parsed them as local time, so "retrieved at" times were shifted.
11. API base URL was hard-coded to `http://localhost:8000`.
12. Tests wrote trips into the developer's `wayfarer.db` (found during this plan).
13. `CORS_ORIGINS` was documented but ignored; origins were hard-coded (found during this plan).

## Feature
- Delete a trip from Saved Journeys (backend endpoint already existed).

## Step groups and commits
1. Plan record — `015: plan correctness and workspace fixes`.
2. Selection endpoint, brief edit reset, run reset, research timeout — `015: persist selections and reset stale research`.
3. Destination-neutral demo fixtures, shared demo price scale, no invented itinerary costs — `015: make demo data destination-neutral`.
4. Timezone-aware timestamps and past-date validation — `015: use timezone-aware timestamps and reject past dates`.
5. Frontend: persisted selection, real edit flow, delete, safe storage, configurable API base — `015: wire selection, edit and delete in workspace`.
6. README and docs — `015: refresh README`.

## Acceptance criteria
- `PUT /api/v1/trips/{id}/selection` accepts only IDs present in the stored options and recomputes itinerary, budget and validation.
- Changing any brief field via `PUT /api/v1/trips/{id}` un-confirms the brief and clears research outputs; an unchanged update keeps them.
- Demo data never names a real airline, hotel brand or region-specific landmark and never invents IATA codes.
- New trips with `start_date` before today are rejected with a validation error; stored older trips still load.
- All API timestamps carry a UTC offset.

## Verification
```powershell
cd backend; .\.venv\Scripts\python -m pytest
cd ..\frontend; npm run lint; npm run build
```
Plus a manual API run: create → confirm → run → change selection → edit brief → delete.

## Completion record
- Status: Done
- Verification (2026-11-01): `pytest` 63 passed, without touching `backend/wayfarer.db`; `npm run lint` clean; `npm run build` succeeded. Manual API run against the live server: run, then select another hotel (budget 1558.44 to 1752.84, persisted), then edit the destination (unconfirmed, options cleared); a past start date gives 422; delete gives 204, then GET gives 404; timestamps end in `Z`.
- Not verified: browser click-through (Chrome extension not connected); live provider calls (no credentials).
