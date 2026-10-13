# Plan 008 — Itinerary Construction Agent

## Goal
Combine researched options into a feasible day-by-day itinerary.

## Drift check
```powershell
git status --short
Get-Content backend/app
```

## Step groups and commits
1. Define itinerary/day/activity schemas and constraints — `008: define itinerary contracts`.
2. Implement deterministic validation primitives for dates, durations, duplicates, and transfers — `008: add itinerary feasibility checks`.
3. Implement itinerary agent to compose candidate schedules — `008: build itinerary planning agent`.
4. Add alternatives and explanation of trade-offs — `008: explain itinerary choices`.
5. Test time zones, overnight travel, opening-hour uncertainty, pace — `008: verify itinerary feasibility`.

## Acceptance criteria
- Every itinerary item maps to a trip date and retains source metadata.
- Travel time is labelled estimated unless a routing provider supplies it.
- No impossible date ordering or duplicate scheduling.
- Unknown opening hours are called out, not guessed.
- User can edit/reorder items.

## Verification
```powershell
cd backend
python -m pytest
```

## Completion record
- Status: Done
- Commits: 008: build itinerary planning agent
- Verification: 21 pytest tests passed. Verified ItineraryAgent date alignment, arrival/departure logistics handling, duplicate prevention, and estimated transfer labelling.
