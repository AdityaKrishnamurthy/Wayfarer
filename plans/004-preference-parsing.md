# Plan 004 — Preference Parsing and Confirmation

## Goal
Translate natural-language requests into an editable, validated TripBrief.

## Drift check
```powershell
git status --short
Get-Content backend/app
```

## Step groups and commits
1. Define preference extraction schema and ambiguity taxonomy — `004: define preference extraction contract`.
2. Implement parser interface and deterministic fallback — `004: add preference parsing service`.
3. Add LLM adapter with structured output and server-side secret handling — `004: integrate structured preference parser`.
4. Add confirm/edit API and tests — `004: support trip brief confirmation`.

## Rules
- Do not silently invent missing dates, origin, traveller count, or budget.
- Return confidence and unresolved questions.
- User confirmation is required before provider searches.
- Keep raw prompt retention minimal and documented.

## Acceptance criteria
- Valid natural-language input becomes a schema-valid draft.
- Ambiguities are surfaced.
- User can edit and confirm the brief.
- Parser failure falls back to a clear manual-entry path.

## Verification
```powershell
cd backend
python -m pytest
```
Test date ranges, flexible dates, missing origin, multiple travellers, budget/currency, contradictory constraints.

## Completion record
- Status: Done
- Commits: 004: support trip brief confirmation
- Verification: 10 pytest tests passed. Tested natural-language intake, missing origin/budget/dates surfacing in unresolved_fields & clarifying_questions, and deterministic fallback parsing.
