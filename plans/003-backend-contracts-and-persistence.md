# Plan 003 — Backend Contracts and Trip Persistence

## Goal
Define stable API schemas and persistence boundaries for trip planning.

## Drift check
```powershell
git status --short
Get-Content backend/requirements.txt
Get-Content PRD.md
```

## Step groups and commits
1. Define Pydantic schemas for TripBrief, constraints, provider metadata, normalized results — `003: define trip and provider contracts`.
2. Define repository/service interfaces and select persistence implementation — `003: add trip persistence layer`.
3. Implement trip create/read/update and run lifecycle endpoints — `003: expose trip lifecycle API`.
4. Add schema validation and API integration tests — `003: test trip lifecycle contracts`.

## Decisions to record
- Pick database only after confirming local and deployment needs; proposed default is PostgreSQL.
- If using SQLAlchemy/Alembic, add them only after documenting the decision in this plan.
- Do not store passport/payment data.

## Acceptance criteria
- Typed request/response schemas with validation.
- Trip data can be created, fetched, and updated.
- API errors have stable machine-readable codes.
- No provider-specific schema leaks into public API contracts.

## Verification
```powershell
cd backend
python -m pytest
```
Include tests for invalid dates, traveller counts, currency, and budget values.

## Completion record
- Status: Done
- Commits: 003: expose trip lifecycle API and contracts
- Verification: 6 pytest tests passed (test_health, test_create_and_get_trip_lifecycle, test_invalid_dates_validation, test_invalid_travellers_count, test_invalid_budget, test_invalid_currency)
- Decisions: SQLite repository pattern selected for local dev with support for external database URLs; zero personal/payment data stored.
