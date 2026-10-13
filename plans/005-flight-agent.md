# Plan 005 — Flight Provider Adapter and Agent

## Goal
Search and normalize flight options without coupling the agent to one provider.

## Drift check
```powershell
git status --short
Get-Content backend/app
Get-Content .env.example
```

## Provider decision
Evaluate Amadeus Self-Service and any alternative available for the intended market. Verify current API access, coverage, production/commercial restrictions, and fare semantics from official documentation before implementation. Do not assume Skyscanner or other consumer sites offer unrestricted public APIs.

## Step groups and commits
1. Record provider decision and supported markets — `005: document flight provider decision`.
2. Implement FlightProvider protocol, normalized models, demo adapter — `005: add flight provider interface`.
3. Implement selected live adapter, OAuth/token handling, timeouts, rate limits — `005: integrate live flight search`.
4. Implement flight agent ranking with explainable criteria — `005: add flight research agent`.
5. Add contract tests, fixtures, freshness labels — `005: verify flight search contracts`.

## Acceptance criteria
- Demo mode works without credentials and is labelled demo.
- Live mode requires valid server-side credentials.
- Each result includes provider, retrieved_at, currency, source URL/reference, and status.
- Provider errors return a typed partial failure, never invented flights.
- Ranking explains price, duration, stops, and preference fit.

## Verification
```powershell
cd backend
python -m pytest
```
Live smoke test only when credentials are configured; never make the test suite depend on live API availability.

## Completion record
- Status: Done
- Commits: 005: add flight provider adapter and flight agent
- Verification: 13 pytest tests passed. Verified DemoFlightAdapter with Freshness.DEMO, Amadeus unconfigured safety check, and FlightAgent constraint-based ranking.
- Decisions: Integrated Amadeus Self-Service specification as live candidate with Demo fallback for offline/demo operations.
