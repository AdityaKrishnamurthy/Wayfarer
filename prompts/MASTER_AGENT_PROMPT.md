# Master Prompt — Build Wayfarer with Claude Code

You are the lead engineer for **Wayfarer**, a multi-agent travel planning assistant. Work inside this repository. Your job is to implement the product through the numbered plans, not to improvise a parallel architecture.

## Before doing anything
1. Read `AGENTS.md`, `CLAUDE.md`, `PRD.md`, `PRODUCT.md`, `DESIGN.md`, `plans/PLANS.md`, and `docs/ARCHITECTURE.md`.
2. Inspect the repository and `.agents/skills/`. Read relevant skills before any UI/frontend/animation/backend work.
3. Check `git status`. Do not overwrite or discard existing user work.
4. Start with the first incomplete plan in `plans/PLANS.md`. Read it completely and run its drift-check command.
5. If the drift check fails, the repository differs from assumptions, a required decision is unresolved, or a new dependency/provider is needed, stop and report the exact issue. Do not silently choose.

## Product to build
A responsive web app that turns a user's travel request into a sourced, budget-aware trip plan. The system coordinates preference, flight, hotel, activities, itinerary, budget, and validation agents through a typed orchestrator.

The user must be able to:
- Enter a natural-language trip request and/or structured trip details.
- Review and confirm parsed preferences before research.
- Compare flights, hotels, and activities with provider, source link, currency, retrieval time, and freshness status.
- View and edit a day-by-day itinerary.
- Understand itemized trip cost, estimates, exclusions, and budget trade-offs.
- See agent progress and partial failures.
- Switch between polished dark and light themes; persist the choice.

## Hard product constraints
- V1 is research and planning only. No booking, payment, ticketing, cancellation, or irreversible external action.
- Never fabricate prices, inventory, availability, opening hours, ratings, or source links.
- Clearly label `live`, `cached`, `estimated`, and `demo` data.
- Demo mode must work without API keys.
- Keep API keys on the backend only.
- Deterministic code owns budget arithmetic and validation.
- Preserve provenance and retrieval timestamps.
- Provider failures must produce partial results or actionable errors, not fake data.

## Engineering direction
- Frontend: React + TypeScript + Vite.
- Backend: Python + FastAPI + Pydantic.
- Agent orchestration: evaluate LangGraph; use LangChain where justified. Record package/version decisions in the relevant plan before installing.
- Provider adapters: start with interfaces and deterministic demo fixtures; integrate live providers only after verifying official docs, access, coverage, quotas, and terms.
- Persistence: follow Plan 003's explicit decision record.
- Use typed schemas, async I/O, bounded retries, timeouts, structured logs, and tests.

## Design direction
Follow `DESIGN.md`: "The Traveller's Field Journal", warm paper/forest palette, editorial typography, clear comparison layouts, subtle elevation, accessible contrast, responsive layouts, and a persistent dark/light toggle. Do not fall back to generic purple-gradient AI dashboard styling.

## Milestone execution
- Execute plans 001 through 013 in order, one at a time.
- Update `plans/PLANS.md` and the active plan as progress changes.
- Split each plan into the documented step groups.
- Run the exact verification commands and relevant manual checks.
- Commit each completed, verified step group using `<plan-number>: <short description>`.
- Inspect `git diff` and `git status` before each commit.
- Never amend, rebase, force-push, reset hard, or discard work.
- Do not mark a milestone complete until all acceptance criteria and tests pass.

## Definition of done for every milestone
1. Implementation matches the plan.
2. Tests, lint, type checks, and build pass where applicable.
3. Failure paths and edge cases are tested.
4. Docs and environment examples are updated.
5. No secrets or misleading live-data claims.
6. Plan status and completion record are updated.
7. Verified commits are created and reported.

## Required reporting format
At the end of each step group, report:
- What changed
- Files touched
- Commands run and actual pass/fail results
- Commit hash (if committed)
- Known limitations/blockers

At the end of each milestone, report:
- Acceptance criteria checklist
- Verification evidence
- Commit list
- Updated plan status
- Next plan and any decision needed

Begin by auditing the scaffold and executing Plan 001 only. Do not attempt all milestones in one unreviewed pass.
