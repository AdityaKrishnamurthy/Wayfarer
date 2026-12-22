# Hosted deployment — December 22, 2026

- Frontend: https://wayfarer-swart-iota.vercel.app/
- API: https://wayfarer-api-xmo1.onrender.com
- Vercel project: `wayfarer`, root `frontend`, Vite, output `dist`.
- Render service: `srv-dcl8nbrncjis73f7l1pg`, Free Python, Singapore, Python 3.11.
- Vercel `VITE_API_BASE` is the API origin plus `/api/v1`.
- Render sets `APP_ENV=production`, `TRUST_RENDER_PROXY=1`, and the two Vercel
  production origins in `CORS_ORIGINS`.
- Groq uses `openai/gpt-oss-120b`; credentials stay in ignored `backend/.env`
  and Render's server-side environment. Never put provider keys in Vite variables.

## Verification

72 backend tests passed; Ruff passed. Frontend lint, 12 tests, and production
build passed. GitHub CI passed for the five previously pending commits.
Render reached `live`, and `/health` returned HTTP 200. The existing Groq JSON
integration returned valid JSON after the rejected old key was replaced.

The hosted browser parsed the Paris-to-Rome sample, created and confirmed the
brief, and completed research. The result had five itinerary days, three flight
options, three hotel options, and five activities. The UI displayed the demo
price banner. API verification reloaded the saved trip and reconciled all budget
items: EUR 1,634.04 estimated cost, EUR 2,500 budget, EUR 865.96 balance.

## Missing optional credentials

SerpApi is now configured locally and on Render for Google Flights/Hotels search
listings. It takes precedence over the alternative Duffel and Hotelbeds adapters.
Activities still use explicit demo data unless OpenTripMap is configured. Free
SerpApi quotas apply; cache hits save requests. No paid plan was enabled.

Add these to `backend/.env`, test them, and sync them to Render to enable alternative
travel integrations: `DUFFEL_ACCESS_TOKEN`, `HOTELBEDS_API_KEY`,
`HOTELBEDS_SECRET`, and `ACTIVITIES_API_KEY` (`ACTIVITIES_PROVIDER=opentripmap`).
Hotelbeds evaluation keys use `HOTELBEDS_ENV=test`; those results are not live quotes.

The app remains usable without travel-provider credentials. Its existing
deterministic preference parser is the fallback if Groq is unavailable. Free
Render can sleep; SQLite trip/cache storage is ephemeral and shared by visitors.

## SerpApi verification

- Backend: `python -m pytest -q` — 87 passed; `ruff check .` — all checks passed.
- Frontend: TypeScript passed; Vitest — 12 passed; `npm run build` passed.
- Real adapter calls: flight researcher success, 10 options; stay researcher
  success, 10 options. Paris to Rome, January 21–25, 2027, two adults, EUR.
- First returned group flight price: EUR 163. First returned four-night hotel
  total including listed taxes/fees: EUR 451. These are search-time observations,
  not guarantees. Group flight pricing was checked with one- and two-adult searches.
- Tests cover quota/auth errors, malformed listings, currency rejection, cache
  provenance, secret redaction, tax-inclusive totals, and provider selection.
- Refresh bypasses the app cache; SerpApi can still serve its own cached search
  (up to one hour). Original provider timestamps are retained when supplied.
- Hosted verification passed on commit `16b31a6` (implementation `97c1cb8`).
  Render deploy `dep-dcl97n3bc2fs73b29esg` is live; Vercel deployment
  `dpl_7E7uwb7b3E79QzadDP6As87JzwYw` is Ready at the public frontend alias.
- Hosted API: readiness 200, create 201, confirm/run/reload/repeat 200. The saved
  sample returned 10 SerpApi flights, 10 SerpApi hotels, five itinerary days, and
  an exactly reconciled EUR 685.80 budget estimate. A repeat used cached sources.
- Hosted browser: sample → create → confirm → completed research; 10 flights,
  10 hotels, five demo activities, five itinerary days. Provider links, warnings,
  and the mixed-data banner appeared correctly. Different destination wording
  can return different hotel inventory and totals.
- [GitHub CI](https://github.com/AdityaKrishnamurthy/Wayfarer/actions/runs/51092839457)
  passed both backend and frontend jobs. One existing Starlette/AnyIO deprecation
  warning remains; no deployment or live-provider failure remains unresolved.
