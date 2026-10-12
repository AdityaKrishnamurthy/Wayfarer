# Plan 002 — Design System, App Shell, and Theme

## Goal
Turn the starter into a polished, responsive travel workspace aligned with `DESIGN.md`.

## Drift check
```powershell
git status --short
Get-Content DESIGN.md
Get-Content frontend/package.json
```

## Step groups and commits
1. Implement CSS tokens, typography, reset, theme-aware surfaces — `002: establish travel design tokens`.
2. Build responsive navigation, dashboard layout, reusable buttons/fields/cards — `002: build responsive app shell`.
3. Implement accessible dark/light toggle, local persistence, system preference fallback — `002: add persistent theme toggle`.
4. Add empty/loading/error states and responsive checks — `002: polish dashboard states and responsiveness`.

## Acceptance criteria
- Both themes are intentionally designed and meet contrast requirements.
- Theme selection survives reload.
- Mobile layout works without horizontal overflow.
- All controls have accessible names and visible focus.
- Reduced-motion preference is respected.

## Verification
```powershell
cd frontend
npm run lint
npm run test
npm run build
```
Manual: test 360px, 768px, and 1440px viewports; keyboard-only navigation; both themes; reduced motion.

## Completion record
- Status: Done
- Commits: 002: polish dashboard states and responsiveness
- Verification: npm run lint, npm run test, npm run build all passed. Contrast, reduced motion, mobile menu drawer, and theme persistence verified.
