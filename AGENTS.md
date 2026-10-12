# AGENTS.md — Multi-Agent Travel Planning Assistant

## Mission
Build a trustworthy, budget-aware multi-agent travel planning application. Read `PRD.md` first; it is the product source of truth. `PRODUCT.md` defines positioning and product principles. `DESIGN.md` is the UI source of truth. `plans/PLANS.md` is the execution index.

## Required reading and workflow
1. Read `PRD.md`, `PRODUCT.md`, and `DESIGN.md` in full.
2. Read `plans/PLANS.md`, then the next incomplete plan in numerical order.
3. Check `.agents/skills/` for a relevant skill before frontend, UI, animation, backend, or agent work. Read its `SKILL.md`.
4. Run that plan's drift-check command before editing. If the repository differs from its assumptions, stop and report the mismatch.
5. Work one plan at a time and in the order shown in `plans/PLANS.md`, unless the user explicitly changes priority.
6. Follow the plan step by step. If a stated result fails, stop and report the failure; do not silently reinterpret the plan.
7. Do not add dependencies, providers, features, or infrastructure that are not named in the active plan. If one is needed, explain why and ask first.
8. Update `plans/PLANS.md` as work progresses. Update the active plan's checklist and verification record.
9. Run all verification commands specified by the plan before committing.
10. At the end of a milestone, report completed work, tests, commit hashes, known limitations, and the next milestone.

## Product and data integrity
- Never represent mock, cached, estimated, or stale data as live availability or live pricing.
- Every result must carry provider, retrieval timestamp, currency, and freshness/status metadata where applicable.
- Clearly distinguish `live`, `cached`, `estimated`, and `demo` results in the UI and API.
- Never claim a booking has been made unless a supported provider confirms it. V1 is research and planning; booking/payment execution is out of scope.
- Preserve source URLs and provider references for flights, hotels, and activities.
- Do not invent inventory, ratings, review counts, cancellation policies, or prices.
- Use deterministic budget calculations in code. LLMs may explain and propose; they must not be the source of arithmetic truth.
- Validate all external API data at the backend boundary. Treat provider and model output as untrusted input.
- Keep secrets server-side. Never expose API keys in browser bundles, logs, commits, screenshots, or documentation examples.
- Use `.env.example` with placeholders only. Never commit `.env`, `.env.local`, credentials, or real personal travel data.
- Ask before making purchases, reservations, sending messages, or other irreversible external actions. V1 must not perform them.

## Agent architecture rules
- Use typed, explicit agent inputs and outputs; avoid unstructured agent-to-agent chat as the application contract.
- The orchestrator owns workflow state, retries, timeouts, cancellation, and error aggregation.
- Agents may run independently where safe, but shared budget and itinerary decisions must use normalized outputs.
- Agents must return evidence/provenance and structured limitations alongside recommendations.
- Use tool/API calls for factual retrieval; use the LLM for preference interpretation, synthesis, and explanation.
- Add bounded retries, request timeouts, rate-limit handling, and graceful partial results.
- Never let an agent silently fabricate a provider response when a tool fails.
- Store only the minimum personal data needed. Do not log passport, payment, or other sensitive data.

## Git workflow
- Use milestone-based, linear commits.
- One commit per completed step group, only after that group's verification passes.
- Commit message format: `<plan-number>: <short description>`, e.g. `005: add flight provider adapter`.
- Do not commit a failing or unverified step group.
- Never run `git reset --hard`, delete user work, amend, or rebase unless explicitly asked.
- Never force-push.
- Before each commit, inspect `git status` and `git diff`; stage only files belonging to the verified step group.
- Keep commits focused. Do not combine unrelated plans.
- If a verification fails, fix within the active plan or stop and report; do not commit broken work.

## Definition of done
A milestone is complete only when:
- All acceptance criteria in its plan are met.
- Its verification commands pass, with results recorded.
- Documentation and environment examples are updated.
- No secrets or misleading demo/live claims are introduced.
- The plan status is updated.
- Its verified step-group commits exist and the working tree is understood.

## Response style
Be concise and specific. Explain trade-offs and uncertainty. Ask one focused clarification when a product decision is genuinely blocking; otherwise follow the documented defaults. Never claim implementation or tests that were not actually performed.
