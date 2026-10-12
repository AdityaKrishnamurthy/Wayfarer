# PRD — Wayfarer: Multi-Agent Travel Planning Assistant

## 1. Product overview
Wayfarer is a web application that turns a traveller's natural-language request and structured preferences into a practical, budget-aware trip plan. It coordinates specialist agents for preference interpretation, flights, accommodation, destination activities, itinerary construction, budget optimization, and final validation.

**Product promise:** one coherent plan, with visible evidence and trade-offs, instead of a pile of disconnected search results.

## 2. Problem
Planning a trip requires repeatedly switching between flight, hotel, maps, attraction, and budgeting sites. Prices and availability change; constraints conflict; and travellers must manually check whether travel times, check-in dates, opening hours, and total costs fit together.

## 3. Target users
- Individuals, couples, families, and small groups planning leisure trips.
- Budget-conscious travellers comparing options and trade-offs.
- Travellers who know their constraints but do not want to manually research every component.

V1 focuses on self-serve leisure travel. It is not a corporate travel management system.

## 4. Core user journey
1. User describes a trip in natural language or completes a guided trip form.
2. Preference Agent extracts origin, destination or destination candidates, dates/flexibility, traveller count, currency, budget, interests, pace, accessibility needs, and hard/soft constraints.
3. User reviews and confirms the interpreted trip brief before external research begins.
4. Flight, hotel, and activities agents research independently using configured provider adapters.
5. Itinerary Agent combines viable options into a day-by-day plan, respecting geography, travel time, opening hours when available, and user pace.
6. Budget Agent calculates itemized totals, allowances, and budget fit using deterministic code.
7. Validation Agent checks date alignment, arithmetic, duplicated activities, missing data, incompatible options, and source freshness.
8. UI presents the plan, alternatives, assumptions, source links, and unresolved questions.
9. User can revise constraints and regenerate affected parts without losing the entire trip context.

## 5. V1 scope
### Must have
- Responsive trip-planning dashboard and guided trip brief.
- Dark/light theme toggle, persisted locally.
- Natural-language preference parsing with editable structured confirmation.
- Multi-agent orchestration with explicit typed state and specialist agents.
- Flight search adapter interface and at least one real provider integration when credentials and supported market access are available.
- Hotel search adapter interface and a documented provider integration path; do not imply Booking.com API access is generally public.
- Activities/places adapter interface with at least one real source or clearly labelled demo mode.
- Search result comparison with price, currency, provider, timestamps, source links, and availability/freshness labels.
- Day-by-day itinerary with activity rationale, estimated transfer gaps, and source references.
- Deterministic budget calculation with configurable currency and contingency.
- Partial-result handling when one provider/agent fails.
- Demo mode that works without credentials and labels all sample data.
- Trip save/load for authenticated or local development mode as defined by the database plan.
- Unit, integration, and end-to-end tests for the critical workflow.
- Setup, provider configuration, architecture, and deployment documentation.

### Should have
- Alternative trip scenarios (cheapest, balanced, comfort).
- Destination suggestions when destination is flexible.
- Map view using a supported map/places provider.
- Export/share a read-only itinerary.
- Per-agent progress and useful failure explanations.

### Out of scope for V1
- Booking, payment, ticket issuance, hotel reservation, cancellation, or refunds.
- Guaranteeing prices or availability after search time.
- Visa/immigration/legal advice.
- Corporate expense workflows.
- Autonomous purchases or external actions.
- Guaranteed optimization across every possible itinerary.

## 6. Functional requirements
### FR-01 Trip brief
Capture origin, destination, departure/return dates, flexibility, travellers, rooms, budget amount/currency, interests, pace, accommodation preferences, flight preferences, and special constraints. Distinguish required constraints from preferences.

### FR-02 Preference parsing
Parse natural language into a versioned schema. Return confidence/ambiguity flags. Never silently infer missing dates, traveller count, or budget. Ask for clarification when a missing value blocks reliable search.

### FR-03 Flight research
Normalize itineraries across providers. Preserve segments, layovers, baggage information when supplied, fare conditions when supplied, total price, currency, source URL, provider ID, and retrieval time. Sort and filter transparently.

### FR-04 Hotel research
Normalize property, location, dates, occupancy, room/board information when supplied, total stay price, cancellation terms when supplied, provider URL, and retrieval time. Do not compare nightly and total-stay prices without clear labelling.

### FR-05 Activities research
Find relevant attractions and experiences using interests, location, trip dates, opening hours when available, duration, cost, and source. Label unknown prices/hours as unknown.

### FR-06 Itinerary generation
Build a realistic sequence by day. Respect trip dates, travel time estimates, opening-hour evidence, user pace, and geographic clustering. Mark estimated durations and uncertain details.

### FR-07 Budget
Show flights, accommodation, activities, local transport estimate, meals/allowances, fees/taxes when supplied, contingency, and grand total. Clearly mark estimates and exclusions. Arithmetic is deterministic and tested.

### FR-08 Orchestration
Run independent research agents concurrently where safe. Track state, status, progress, timeout, retry, cancellation, and partial failures. The final response must identify missing components.

### FR-09 Validation
Check that selected flight dates match trip dates, hotel dates cover the stay, occupancy is compatible, itinerary dates are valid, totals reconcile, and no unsupported live claims exist.

### FR-10 Revision
Allow a user to change a constraint (e.g. budget or dates) and rerun affected agents while retaining unaffected research when still valid. Cached data must show its age.

## 7. Non-functional requirements
- Security: server-side secrets, input validation, safe logging, rate limiting, dependency hygiene.
- Reliability: provider timeouts, bounded retries, graceful partial results, clear errors.
- Performance: async provider calls; stream or poll progress without blocking the UI.
- Accessibility: keyboard support, visible focus, semantic labels, adequate contrast in both themes, reduced-motion support.
- Responsive: usable on mobile, tablet, and desktop.
- Observability: structured logs with correlation/trip-run IDs, no secrets or sensitive personal data.
- Maintainability: provider adapters, typed schemas, deterministic services, documented contracts.
- Data integrity: provenance, timestamps, currency, and explicit freshness labels.

## 8. Product constraints and assumptions
- Provider API access, geographic coverage, rate limits, and commercial terms vary. Verify each provider before selecting it for production.
- V1 uses a provider-adapter pattern so a provider can be replaced without changing agent contracts.
- Demo mode is a first-class development path, never represented as live research.
- LLM output is not authoritative for prices, inventory, schedules, or arithmetic.
- The default currency may be inferred from the selected origin only as a suggested value and must be editable.

## 9. Success criteria
- A user can complete a demo trip plan end-to-end without API credentials.
- With configured credentials, supported real providers return source-linked results and accurate retrieval metadata.
- The app can return a useful partial plan if one provider fails.
- Budget totals reconcile exactly with their displayed line items.
- The itinerary passes deterministic date and consistency checks.
- User can switch themes and the choice persists after reload.
- No test or UI state labels demo data as live.

## 10. Open decisions (resolve in plans, not by guessing)
- Which flight and hotel providers are available for the intended launch market and commercial use?
- Which activities/places provider and map provider are selected?
- Authentication vs local-first saved trips for the first release?
- Which LLM provider/model and structured-output mechanism are used?
- Which deployment target and database hosting are selected?
