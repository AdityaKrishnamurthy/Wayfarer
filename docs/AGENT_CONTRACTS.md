# Agent Contracts (Target Design)

All contracts should be implemented as Pydantic models and versioned deliberately.

## Shared context
- Confirmed `TripBrief`
- Locale and currency
- User-selected hard constraints and soft preferences
- Run ID and correlation ID
- Provider configuration (never raw secrets)

## Specialist responsibilities
- Preference Agent: parse and clarify, no external price claims.
- Flight Agent: retrieve and normalize flight options.
- Hotel Agent: retrieve and normalize accommodation options.
- Activities Agent: retrieve and normalize attractions/experiences.
- Itinerary Agent: schedule selected candidates and identify feasibility gaps.
- Budget Agent: call deterministic calculator and propose trade-offs.
- Validation Agent: independently check consistency, provenance, freshness, and totals.
- Orchestrator: workflow control; it is not another free-form reasoning agent.

## Prohibited behavior
- Inventing inventory, price, opening hours, review scores, or booking confirmation.
- Treating LLM-generated text as a provider result.
- Summing currencies without conversion metadata.
- Hiding failed/partial agents.
