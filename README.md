# Wayfarer

[![CI](https://github.com/AdityaKrishnamurthy/Wayfarer/actions/workflows/ci.yml/badge.svg)](https://github.com/AdityaKrishnamurthy/Wayfarer/actions/workflows/ci.yml)
[![Live Demo](https://img.shields.io/badge/demo-live-245B4A)](https://wayfarer-swart-iota.vercel.app/)

A budget-aware, multi-agent travel planning assistant. Describe a trip in plain language. Wayfarer then confirms the brief with you, researches flights, stays and things to do in parallel, builds a day-by-day itinerary and works out a deterministic budget. Every result shows where it came from.

Built with **React + TypeScript + Vite** (frontend) and **FastAPI + Python** (backend).

> Wayfarer is a research and planning tool. It does not book, pay, issue tickets or guarantee prices or availability.

---

## Hosted demo

**[Open Wayfarer](https://wayfarer-swart-iota.vercel.app/)** · **[API health](https://wayfarer-api-xmo1.onrender.com/health)**

### Integrations running in the hosted app

| Integration | What it does | Hosted status |
|---|---|---|
| Groq (`openai/gpt-oss-120b`) | Parses natural-language travel requests into an editable brief | Configured and verified |
| SerpApi Google Flights + Flights Autocomplete | Resolves cities to airport search locations and retrieves flight fares for the requested dates and party | Configured and verified |
| SerpApi Google Hotels | Retrieves stays, guest ratings, amenities, and total stay prices; uses tax-inclusive totals when supplied | Configured and verified |
| OpenTripMap | Optional activity/place research | Not configured; activities use labelled demo data |

Duffel and Hotelbeds remain available as alternative adapters. SerpApi takes
precedence when its key is configured. Flights and hotels show their own live or
cached status; demo activities retain explicit placeholder-price labels.

### Try It Out

1. Click **Try: 5 days in Rome from Paris** to load a complete sample.
2. Click **Parse with AI** to try the configured Groq preference parser, then review the details.
3. Create the brief and click **Confirm brief & launch agents**.
4. Open **Daily Itinerary** and **Budget Engine**, or compare flight and accommodation options.

Groq handles preference parsing. SerpApi supplies Google Flights and Google Hotels
search listings with prices for the requested party and dates. Search prices are
indicative, can change, and must be verified with the airline or hotel. Round-trip
flight listings display outbound segments; select and verify the return leg at the
source. Activities still use clearly labelled **Demo** data with placeholder costs.
The API runs on Render Free and can take about a minute to wake after inactivity.
Saved demo trips use temporary SQLite storage and reset on restart or redeploy;
use sample details because the demo archive is shared.

### Screenshots

**Trip intake and editable brief**

![Wayfarer trip intake](docs/screenshots/overview.jpg)

**Completed sample trip and budget breakdown**

![Wayfarer completed trip budget](docs/screenshots/detail.jpg)

<!-- Walkthrough GIF placeholder: sample brief, confirmation, parallel agent statuses, five-day itinerary, and itemized budget. -->

### Deploy the demo

1. In Render, create a Blueprint from this repository and select `main`. The Blueprint configures a free Python web service with root `backend`, `pip install -r requirements.txt`, a single Uvicorn worker, and `/health` as the health check. Enter the eventual Vercel production URL in `CORS_ORIGINS`, with no trailing slash. If the URL changes, update this value and redeploy the backend.
2. In Vercel, import the repository with root `frontend`, the Vite preset, Node.js 24, build command `npm run build`, and output directory `dist`. Set Production `VITE_API_BASE` to the Render HTTPS URL followed by `/api/v1` and deploy.
3. Set server-side `SERPAPI_API_KEY` on Render for Google Flights and Hotels searches. Set `LLM_API_KEY` (Groq), `LLM_PROVIDER=groq`, and `LLM_MODEL=openai/gpt-oss-120b` for natural-language parsing. Leave provider keys unset only when you want fixture research. Never put these secrets in Vite variables. Check `/health/readiness`, run the Rome sample, and verify the provider labels, itinerary, and budget.

The Render free filesystem is ephemeral. The SQLite trip and cache data reset after a restart, spin-down, or redeploy. The demo uses a shared trip archive, so use sample trip details. The production limiter allows 10 research runs and 10 preference parses per IP per hour with one backend worker.


## Contents

- [Features](#features)
- [How it works](#how-it-works)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [Data honesty](#data-honesty)
- [API](#api)
- [Testing](#testing)
- [Project structure](#project-structure)
- [Known limitations](#known-limitations)

---

## Features

- **Natural-language intake**: "5 days in Rome from Paris in May, 2 adults, €2,500, food and history". It is parsed into a structured brief with clarifying questions and stated assumptions. It uses Groq when configured and falls back to a deterministic parser otherwise.
- **Human confirmation gate**: no research runs until you confirm the brief.
- **Parallel research agents** for flights, accommodation and activities, with explainable ranking.
- **Real flight and hotel search** through SerpApi's Google Flights, Flights Autocomplete, and Google Hotels APIs, with party/date/currency parameters and public source links.
- **Validated pricing**: group flight fares are not multiplied again, hotel totals cover the requested stay, and incomplete prices or currency mismatches are rejected. Provider notes disclose taxes, local flight times, and return-leg limitations.
- **Quota-aware caching**: SQLite caches flight and hotel results, preserves source timestamps, and marks cache hits. Refresh bypasses the app cache; upstream SerpApi caching may still apply.
- **Visible provider failures**: authentication, quota, timeout, and malformed-response failures never silently become demo prices. API keys stay on the backend and are redacted from HTTP-client logs.
- **Day-by-day itinerary** paced to your travel style (relaxed, balanced, fast).
- **Deterministic budget**: `Decimal` arithmetic in code, with contingency, budget status and trade-off suggestions. No LLM arithmetic.
- **Change your picks**: choose a different flight or hotel and the itinerary and budget are recalculated and saved.
- **Edit and re-run**: changing the brief clears outdated results so stale data never stays attached to a trip.
- **Saved journeys**: reopen or delete earlier trips.
- **Clickable provenance**: each result links to a page where you can check it, and shows provider, retrieval time and freshness label.
- **Light and dark themes**, responsive layout, keyboard and screen-reader support.

## How it works

```
Natural-language request
        │
        ▼
Preference parser (Groq LLM or deterministic fallback)
        │
        ▼
Trip brief ── user confirms ──┐
                              ▼
            ┌──────── Orchestrator ────────┐
            ▼               ▼              ▼
     Flight agent     Stay agent     Local explorer      (run in parallel,
     (SerpApi /      (SerpApi /     (OpenTripMap /       partial failures tolerated)
       Duffel)       Hotelbeds)       demo)
            └───────────────┬──────────────┘
                            ▼
                    Itinerary agent
                            ▼
              Deterministic budget engine
                            ▼
                    Validation checks
```

| Agent | Code | Live provider | Without credentials |
|---|---|---|---|
| Preference analyst | `backend/app/services/preference_parser.py` | Groq | Rule-based parser |
| Flight researcher | `backend/app/adapters/flights/` | SerpApi Google Flights, or Duffel | Labelled demo data |
| Stay researcher | `backend/app/adapters/hotels/` | SerpApi Google Hotels, or Hotelbeds | Labelled demo data |
| Local explorer | `backend/app/adapters/activities/` | OpenTripMap | Labelled demo data |
| Itinerary architect | `backend/app/adapters/itinerary/` | n/a | n/a |
| Budget engine | `backend/app/adapters/budget/` | n/a | n/a |
| Orchestrator & validation | `backend/app/orchestration/` | n/a | n/a |

## Quick start

### Prerequisites

- Python 3.11+
- Node.js 24 and npm

### Run everything with one command

With Docker Desktop running, start the demo stack from the repository root:

```sh
docker compose up -d --build
```

Open <http://localhost:5173>. Nginx serves the built frontend and forwards API requests to FastAPI. The `wayfarer-data` named volume keeps trip history and cached data through a container restart. Stop both services with `docker compose down`.

### Run without Docker

From the project root:

```powershell
npm run dev
```

The launcher creates the backend virtual environment and installs missing dependencies. It starts FastAPI on <http://localhost:8000> and Vite on <http://localhost:5173> on Windows, macOS, and Linux.

Open **<http://localhost:5173>**. Press **Ctrl+C** to stop both servers. Restart after editing the backend environment or code. If either port is occupied, free the port before starting. Windows users can also run `./run.ps1`. From `frontend/`, `npm run dev` starts Vite alone.

### Verify the Rome sample

Load the sample trip, create and confirm its brief, and run research. Check the **Demo data** banner, five itinerary days, and an itemized budget. Reopen the trip from history and verify the same results. The Docker setup runs without provider keys.

### Run each part separately

Backend:

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Frontend (in a second terminal):

```powershell
cd frontend
npm install
npm run dev
```

On macOS or Linux, use `python3 -m venv .venv` and `source .venv/bin/activate` instead.

## Configuration

Copy `.env.example` to `backend/.env` and fill in what you have. Every key is optional: without provider keys Wayfarer runs entirely on clearly labelled demo data.

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLite location, default `sqlite:///./wayfarer.db` |
| `CORS_ORIGINS` | Allowed frontend origin, default `http://localhost:5173` |
| `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL` | Groq natural-language parsing |
| `SERPAPI_API_KEY` | Google Flights and Hotels search listings; takes precedence over Duffel/Hotelbeds |
| `DUFFEL_ACCESS_TOKEN` | Duffel flight search |
| `HOTELBEDS_API_KEY`, `HOTELBEDS_SECRET`, `HOTELBEDS_ENV` | Hotelbeds hotel search (`test` or `live`) |
| `ACTIVITIES_PROVIDER`, `ACTIVITIES_API_KEY` | OpenTripMap places |

Set `FLIGHT_CACHE_TTL_SECONDS`, `HOTEL_CACHE_TTL_SECONDS`, or `ACTIVITY_CACHE_TTL_SECONDS` to change the cache lifetime, or use `0` to disable that provider's cache. `/health/readiness` reports hits, misses, hit rate, and avoided provider searches since the process started. Force refreshes are excluded from the hit rate.

The frontend calls `http://localhost:8000/api/v1` by default. To point it elsewhere, set `VITE_API_BASE` in `frontend/.env` (see `frontend/.env.example`).

### Getting provider keys

SerpApi: create a [free account](https://serpapi.com/users/sign_up), set
`SERPAPI_API_KEY` in `backend/.env` and your backend host, and restart. The free
account currently includes 250 searches/month, shared between engines. Each new
flight search can use two city-autocomplete requests plus one fare request; hotel
search uses one request. Repeated searches use the app cache and SerpApi cache.
Quota/authentication errors stay visible and never silently switch to demo prices.
Do not put this key in Vite environment variables. Hotels without a total stay
price are omitted; tax inclusion is disclosed in provider notes. Guest ratings
come from the provider, and flight timestamps remain local without invented offsets.

| Provider | Sign up | Free access | Result label |
|---|---|---|---|
| Groq | <https://console.groq.com> | Free tier | n/a (parsing only) |
| SerpApi (Google Flights, Flights Autocomplete, Google Hotels) | <https://serpapi.com/users/sign_up> | Free account: 250 searches/month shared across engines | `live` or `cached`; verify final price and availability |
| Duffel (flights) | <https://app.duffel.com/join> | Test token returns the sandbox airline "Duffel Airways" | `demo` (test token), `live` (live token) |
| Hotelbeds (hotels) | <https://developer.hotelbeds.com/register/> | Evaluation key, 50 requests/day | `estimated` (evaluation), `live` (`HOTELBEDS_ENV=live`) |
| OpenTripMap (activities) | <https://opentripmap.io/product> | Free API key | `live` (no admission prices) |

`GET /health/readiness` shows which providers are configured under `providers_configured`. Amadeus Self-Service, used in earlier versions, was shut down by Amadeus in July 2026 and has been removed.

## Data honesty

- **Freshness labels** on every result: `live` (fresh provider response, not a booking or availability guarantee), `estimated` (real source, indicative price), `cached`, or `demo` (sample data).
- **Demo data is generic and fictional**: carriers such as "Demo Air", hotels named after your destination, no real brands, no invented airport codes. Demo prices are placeholders, not quotes or currency conversions.
- **No silent fallback**: if a configured provider fails, the agent reports the failure. It never swaps in demo data quietly.
- **No currency conversion**: offers priced in a currency other than the trip currency are excluded, with a note explaining why.
- **Unknown prices stay unknown**: activities without a listed price show "Price not listed", and budget lines say "Estimated" unless the price is live.
- **Secrets stay on the server**: provider keys live in `backend/.env` (git-ignored) and never reach the browser.

## API

Interactive docs: [hosted API](https://wayfarer-api-xmo1.onrender.com/docs) · <http://localhost:8000/docs>

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/v1/trips/parse-preference` | Parse a natural-language request |
| `POST` | `/api/v1/trips` | Create a trip brief |
| `GET` | `/api/v1/trips` | List trips |
| `GET` | `/api/v1/trips/{id}` | Get a trip plan |
| `PUT` | `/api/v1/trips/{id}` | Edit the brief (clears research if anything changed) |
| `POST` | `/api/v1/trips/{id}/confirm` | Confirm the brief |
| `POST` | `/api/v1/trips/{id}/run` | Run research, itinerary and budget |
| `PUT` | `/api/v1/trips/{id}/selection` | Choose a flight and/or hotel and recalculate |
| `DELETE` | `/api/v1/trips/{id}` | Delete a trip |
| `GET` | `/health`, `/health/readiness` | Health and configuration status |

## Testing

```powershell
# Backend: provider calls mocked; uses a temporary database
cd backend
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python -m ruff check .

# Frontend: type check, tests and production build
cd ../frontend
npm run lint
npm test
npm run build
```

Deployment verification: **87 backend tests**, **12 frontend tests**, Ruff,
TypeScript, and the production build passed. Hosted browser and API checks
completed a five-day sample with **10 flight options and 10 hotel options**,
verified saved results and cached repeat searches, and reconciled the budget.
See the [deployment verification record](docs/deployment.md) and
[successful CI run](https://github.com/AdityaKrishnamurthy/Wayfarer/actions/runs/51092839457).

## Project structure

```
Wayfarer/
├── backend/
│   ├── app/
│   │   ├── adapters/        # flights, hotels, activities, itinerary, budget agents and providers
│   │   ├── api/v1/          # REST endpoints
│   │   ├── db/              # SQLite trip repository
│   │   ├── orchestration/   # orchestrator and plan validation
│   │   ├── schemas/         # Pydantic contracts
│   │   └── services/        # LLM, preference parsing, geocoding
│   └── tests/
├── frontend/src/            # React app (App.tsx, api.ts, types.ts, styles.css)
├── docs/                    # architecture, agent contracts, provider decisions
├── run.ps1                  # one-command launcher
└── package.json             # `npm run dev` from the root
```

Further reading: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`docs/AGENT_CONTRACTS.md`](docs/AGENT_CONTRACTS.md), [`docs/PROVIDER_STRATEGY.md`](docs/PROVIDER_STRATEGY.md).

## Known limitations

- SerpApi flight/hotel adapters have both mocked-response tests and successful real hosted searches. The optional Duffel and Hotelbeds adapters still need first-use checks with your own credentials. See `docs/PROVIDER_STRATEGY.md`.
- SerpApi search prices can change. Round-trip flight listings display outbound segments; select and verify the return leg at the source. Activities remain demo data in the hosted deployment.
- No currency conversion, so mismatched-currency offers are hidden.
- Provider results use a SQLite cache. Defaults are 15 minutes for flights, 60 minutes for stays, and 24 hours for activities. Cached sources retain their original retrieval time. **Refresh live prices** bypasses the cache and may consume provider quota.
- SerpApi's free quota is shared across flight, hotel, and autocomplete searches. Quota exhaustion is reported as a provider failure. Free Render can sleep, and its shared SQLite trip/cache data is ephemeral.
