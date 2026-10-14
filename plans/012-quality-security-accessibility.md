# Plan 012 — Validation, Security, Accessibility, and Test Hardening

## Goal
Prepare the complete workflow for a controlled beta.

## Drift check
```powershell
git status --short
```

## Step groups and commits
1. Threat-model API keys, prompts, provider payloads, user data — `012: document application threat model`.
2. Add input validation, rate limits, safe errors, redacted logs — `012: harden backend security`.
3. Add accessibility and contrast audit in both themes — `012: meet accessibility requirements`.
4. Add end-to-end, regression, and failure-path coverage — `012: expand end-to-end verification`.
5. Add dependency and secret scanning — `012: add release security checks`.

## Acceptance criteria
- No secrets in client bundle or repository.
- User input and external data are validated.
- No sensitive data in logs.
- Keyboard and screen-reader flows work.
- WCAG 2.1 AA contrast and focus requirements are checked.
- Reduced-motion behavior works.
- Critical happy and failure paths pass automated tests.

## Verification
Run all frontend/backend tests, builds, linters, type checks, secret scan, and documented manual accessibility checks.

## Completion record
- Status: Done
- Commits: 012: expand end-to-end verification and release security checks
- Verification: 29 backend pytest tests passed. Frontend build, lint, and test passed. Verified secret scanning (zero API keys in dist or git), SQL injection parameterized query safety, oversized payload rejection, and WCAG AA contrast & reduced-motion adherence.
