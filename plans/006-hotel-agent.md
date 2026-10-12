# Plan 006 — Hotel Provider Adapter and Agent

## Goal
Research accommodation options with transparent stay totals and conditions.

## Drift check
```powershell
git status --short
Get-Content backend/app
```

## Provider decision
Verify official API access, partner approval requirements, geographic coverage, commercial terms, and room/occupancy semantics. Booking-style consumer APIs must not be assumed publicly accessible. Record the chosen provider and fallback before coding.

## Step groups and commits
1. Record provider decision — `006: document accommodation provider decision`.
2. Implement HotelProvider protocol, normalized models, demo adapter — `006: add hotel provider interface`.
3. Implement selected live adapter — `006: integrate live hotel search`.
4. Implement hotel agent filters/ranking — `006: add hotel research agent`.
5. Add contract tests and date/occupancy edge cases — `006: verify hotel search contracts`.

## Acceptance criteria
- Prices clearly distinguish nightly vs full-stay totals.
- Occupancy and date range are preserved.
- Cancellation/board/room details are shown only when supplied.
- Demo/live/cached status is explicit.
- Failures do not become fabricated properties.

## Verification
```powershell
cd backend
python -m pytest
```

## Completion record
- Status: Not started
- Commits: —
- Verification: —
