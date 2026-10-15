# Plans Index

Execution order is sequential. Update status and evidence as each plan progresses.

| Plan | Milestone | Status | Depends on |
|---|---|---|---|
| 001 | Foundation, repository conventions, runnable skeleton | Done | — |
| 002 | Design system, responsive app shell, theme persistence | Done | 001 |
| 003 | Backend contracts, persistence, trip lifecycle | Done | 001 |
| 004 | Preference parsing and trip brief confirmation | Done | 003 |
| 005 | Flight provider adapter and flight agent | Done | 003, 004 |
| 006 | Hotel provider adapter and hotel agent | Done | 003, 004 |
| 007 | Activities and destination research agent | Done | 003, 004 |
| 008 | Itinerary construction agent | Done | 005, 006, 007 |
| 009 | Deterministic budget engine and budget agent | Done | 005, 006, 007, 008 |
| 010 | Multi-agent orchestration, progress, partial failure | Done | 004–009 |
| 011 | Trip workspace UI and end-to-end integration | Done | 002, 010 |
| 012 | Validation, security, accessibility, test hardening | Done | 011 |
| 013 | Documentation, deployment, release readiness | Done | 012 |
| 014 | Live provider replacement, clickable provenance | Done | 013 |
| 015 | Correctness and workspace fixes | In progress | 014 |

## Rules
- `Ready` means the plan can begin once dependencies are complete.
- `In progress` means an agent has started the plan after passing its drift check.
- `Blocked` means a documented dependency or user decision prevents progress.
- `Done` requires all acceptance criteria and verification to pass.
- Record commit hashes and verification output in each plan's completion section.
- Never mark a plan done because files were merely created.
