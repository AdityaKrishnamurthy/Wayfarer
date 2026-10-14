# Plan 010 — Multi-Agent Orchestration

## Goal
Coordinate agents through an observable, recoverable workflow.

## Drift check
```powershell
git status --short
Get-Content backend/app
```

## Step groups and commits
1. Define typed run state, agent result envelope, status enum — `010: define orchestration state contracts`.
2. Implement orchestrator graph/workflow and dependency edges — `010: implement multi-agent workflow`.
3. Add concurrency, timeout, bounded retry, cancellation — `010: add resilient agent execution`.
4. Add progress events and partial-result aggregation — `010: expose agent progress and partial results`.
5. Add trace/correlation IDs and redacted structured logs — `010: add orchestration observability`.

## Framework decision
Evaluate LangGraph for explicit stateful orchestration. Use LangChain components only where useful. Record exact package choices and versions before adding dependencies. Do not build a free-form agent swarm.

## Acceptance criteria
- Preference confirmation gates research.
- Flight/hotel/activities can run concurrently where independent.
- Itinerary waits for required research results.
- Budget uses normalized results.
- Validation runs before plan publication.
- One failed agent does not erase successful results.
- Cancellation and timeouts are handled.

## Verification
```powershell
cd backend
python -m pytest
```
Test success, one-provider failure, all-provider failure, timeout, retry exhaustion, cancellation, and malformed agent output.

## Completion record
- Status: Done
- Commits: 010: add orchestration observability and resilient workflow
- Verification: 26 pytest tests passed. Verified user confirmation gating, parallel execution of research agents, graceful partial failure resilience, itinerary & budget aggregation, and validation checks.
