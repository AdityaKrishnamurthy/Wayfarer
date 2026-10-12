# System Architecture

## High-level shape
```text
React UI
  └── FastAPI REST API
       ├── Trip Brief / Trip Run services
       ├── Orchestrator (typed workflow state)
       │    ├── Preference Agent
       │    ├── Flight Agent ── Flight Provider Adapter(s)
       │    ├── Hotel Agent ─── Hotel Provider Adapter(s)
       │    ├── Activities Agent ─ Activities Provider Adapter(s)
       │    ├── Itinerary Agent
       │    ├── Budget Agent ── deterministic calculator
       │    └── Validation Agent
       ├── Persistence repositories
       └── LLM adapter (server-side only)
```

## Architectural boundaries
- API schemas are provider-neutral.
- Provider adapters normalize third-party responses into internal models.
- Agents receive typed inputs and return typed result envelopes.
- Orchestrator owns execution order, concurrency, timeouts, retries, cancellation, and partial failure.
- Services own deterministic rules: money arithmetic, date validation, deduplication, and consistency checks.
- LLM calls are used for language understanding, ranking explanations, and synthesis, not authoritative external facts.

## Suggested run state
`trip_id`, `run_id`, `brief`, `provider_results`, `agent_statuses`, `itinerary_draft`, `budget_summary`, `validation_findings`, `warnings`, `started_at`, `completed_at`.

## Agent result envelope
Every agent result should include:
- `status`: success | partial | failed | skipped
- `data`: typed domain payload or null
- `sources`: provider, external reference, URL, retrieved_at, freshness
- `warnings`: human-readable caveats
- `error`: stable code and safe message when applicable
- `duration_ms`

## Provider freshness
- `live`: fetched during the current run from provider.
- `cached`: fetched earlier; show timestamp and age.
- `estimated`: derived by application from explicit assumptions.
- `demo`: deterministic sample fixture; never presented as a real quote.
