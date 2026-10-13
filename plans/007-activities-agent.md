# Plan 007 — Activities and Destination Research

## Goal
Find relevant places and activities using location, dates, interests, and pace.

## Drift check
```powershell
git status --short
Get-Content backend/app
```

## Provider decision
Compare a places/activities data source (for example OpenTripMap, Google Places, or another provider) against coverage, licensing, attribution, quotas, and opening-hours/cost fields. Record decision before adding SDKs.

## Step groups and commits
1. Record provider and attribution decision — `007: document activities provider decision`.
2. Implement ActivitiesProvider protocol and demo adapter — `007: add activities provider interface`.
3. Implement live search and normalized place/activity models — `007: integrate activities research`.
4. Implement relevance ranking and agent — `007: add destination activities agent`.
5. Add tests for missing prices/hours and duplicate places — `007: verify activities research`.

## Acceptance criteria
- Unknown cost or opening hours remain unknown.
- Recommendations explain interest and location fit.
- Source and retrieval time are retained.
- Duplicate or low-confidence matches are filtered or flagged.

## Verification
```powershell
cd backend
python -m pytest
```

## Completion record
- Status: Done
- Commits: 007: add destination activities agent
- Verification: 20 pytest tests passed. Verified DemoActivitiesAdapter with Freshness.DEMO, interest-based relevance ranking, duplicate place filtering, and OpenTripMap unconfigured safety check.
- Decisions: Documented OpenTripMap/Google Places provider criteria; implemented Demo adapter and OpenTripMap live adapter shell.
