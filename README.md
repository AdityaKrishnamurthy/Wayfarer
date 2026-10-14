# Wayfarer — Multi-Agent Travel Planning Assistant

A budget-aware, multi-agent travel research and itinerary application built with **React + TypeScript + Vite** and **FastAPI + Python**. Wayfarer coordinates specialist research agents (Intake & Preference, Flight, Accommodation, Destination Exploration, Itinerary Synthesis, and Deterministic Budget Engine) to construct a sourced, transparent, day-by-day expedition plan.

> **Status:** All implementation plans (001 through 013) are complete and verified. Supports both live provider adapters (Groq LLM, Amadeus, OpenTripMap) and self-contained zero-credential demonstration fixtures with honest provenance labels (`live`, `cached`, `estimated`, `demo`).

---

## Architecture & Specialized Agent Team

1. **Preference Analyst Agent** (`backend/app/services/preference_parser.py`):
   - Natural language intake powered by Groq LLM (OpenAI-compatible chat completion endpoint).
   - Surfaces ambiguities, clarifying questions, and assumptions.
   - Deterministic regex & keyword fallback parser when offline or without credentials.
2. **Flight Researcher Agent** (`backend/app/adapters/flights/`):
   - Searches and normalizes flight options via Amadeus Self-Service or realistic demo fixtures.
   - Evaluates constraints (non-stop preferences, cabin, duration, price) with explainable ranking.
3. **Stay Researcher Agent** (`backend/app/adapters/hotels/`):
   - Researches lodging matching dates and occupancy.
   - Calculates total stay vs nightly rates, preserves cancellation policies and amenity tags.
4. **Local Explorer Agent** (`backend/app/adapters/activities/`):
   - Discovers cultural sights, culinary walks, and nature trails tailored to user interests and travel pace.
   - Deduplicates places and avoids fabricating unknown fees.
5. **Itinerary Architect Agent** (`backend/app/adapters/itinerary/`):
   - Generates day-by-day expedition timelines (Day 1 arrival through Day N departure).
   - Bundles geographically sensible activities with estimated transfer buffers.
6. **Deterministic Budget Engine** (`backend/app/adapters/budget/`):
   - Calculates financial totals and contingencies using Python `Decimal` arithmetic.
   - LLMs never compute arithmetic truth. Generates actionable trade-off proposals.
7. **Validation & Orchestrator** (`backend/app/orchestration/`):
   - Gated user confirmation before external research executes.
   - Parallel agent execution with graceful partial failure resilience.

---

## Quick Start

### Prerequisites
- **Node.js 20+** and npm
- **Python 3.11+**
- Git

### 1. Backend Setup & Run

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- API Documentation: [http://localhost:8000/docs](http://localhost:8000/docs)
- Health Check: [http://localhost:8000/health](http://localhost:8000/health)
- Readiness Check: [http://localhost:8000/health/readiness](http://localhost:8000/health/readiness)

### 2. Frontend Setup & Run

```powershell
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in your browser.

---

## Environment Configuration

Copy `.env.example` to `backend/.env` for local configuration:

```env
APP_ENV=development
APP_NAME=Wayfarer API
API_PREFIX=/api/v1
CORS_ORIGINS=http://localhost:5173

# Database (defaults to local SQLite database: wayfarer.db)
DATABASE_URL=sqlite:///./wayfarer.db

# LLM Provider (Groq API key for natural language preference parsing)
LLM_PROVIDER=groq
LLM_API_KEY=your_groq_api_key_here
LLM_MODEL=openai/gpt-oss-120b

# Flight Provider (Amadeus test credentials)
AMADEUS_CLIENT_ID=
AMADEUS_CLIENT_SECRET=

# Activities & Places Provider
ACTIVITIES_PROVIDER=opentripmap
ACTIVITIES_API_KEY=
```

*Note: Wayfarer operates seamlessly in Demo mode even if provider credentials are not supplied.*

---

## Running Automated Tests

### Backend Tests (Pytest)
```powershell
cd backend
.\.venv\Scripts\python -m pytest
```
*Runs all 30 tests covering health, trips CRUD, preference parsing, flight ranking, accommodation arithmetic, activity deduplication, itinerary timeline, budget calculations, orchestration resilience, and security.*

### Frontend Tests, Typechecks & Build
```powershell
cd frontend
npm run lint
npm run test
npm run build
```

---

## Data Honesty & Boundaries

- **V1 is research and planning only**: It does not book, pay, issue tickets, cancel reservations, or guarantee third-party inventory.
- **Explicit Provenance**: Every result displays provider name, retrieval timestamp, currency, and freshness label (`live`, `cached`, `estimated`, `demo`).
- **Zero Secret Leaks**: Server-side credential isolation ensures client bundles and git commits contain no secrets.
