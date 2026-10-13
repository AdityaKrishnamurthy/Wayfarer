# Plan 009 — Deterministic Budget Engine

## Goal
Calculate a transparent trip total and identify budget trade-offs.

## Drift check
```powershell
git status --short
Get-Content backend/app
```

## Step groups and commits
1. Define money/currency/estimate models and rounding rules — `009: define budget calculation contracts`.
2. Implement deterministic line-item calculator — `009: implement budget calculation engine`.
3. Implement budget agent to propose changes using calculated facts — `009: add budget optimization agent`.
4. Add property-based or table-driven arithmetic tests — `009: verify budget calculations`.

## Rules
- Use decimal arithmetic, not binary floating-point, for money.
- Never add different currencies without a documented FX conversion and timestamp.
- Distinguish confirmed prices from estimates and unknowns.
- Taxes/fees are included only when provider data says so.
- LLM does not calculate authoritative totals.

## Acceptance criteria
- Displayed total equals itemized components under documented rounding.
- Budget variance and contingency are explicit.
- Alternatives explain what changed and why.
- Unknown costs are visible and excluded from confirmed subtotal.

## Verification
```powershell
cd backend
python -m pytest
```

## Completion record
- Status: Done
- Commits: 009: add budget optimization agent
- Verification: 23 pytest tests passed. Verified exact decimal rounding, itemized subtotal summation, contingency allowances, and over/under-budget trade-off proposals.
