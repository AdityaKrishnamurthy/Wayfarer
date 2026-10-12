# Claude Code Instructions

This file intentionally mirrors the project workflow in `AGENTS.md`. If the two ever differ, stop and ask which instruction should govern; do not silently choose.

Read `AGENTS.md`, `PRD.md`, `PRODUCT.md`, `DESIGN.md`, and `plans/PLANS.md` before implementation. Follow the numbered plans in order, run each plan's drift check, inspect `.agents/skills/` before relevant work, and do not add unplanned dependencies or providers.

Use milestone-based linear commits. Commit only verified step groups using `<plan-number>: <short description>`. Never amend, rebase, force-push, or discard work without explicit permission.

Keep provider keys on the server. Label demo/cached/estimated/live data honestly. Do not fabricate prices or availability, and do not execute bookings or payments in v1. See `AGENTS.md` for the full rules and definition of done.
