# Plan 001 — Foundation and Runnable Skeleton

## Goal
Establish the repository baseline and prove the frontend and backend can run independently.

## Scope
- Confirm Node 20+ and Python 3.11+.
- Keep the chosen stack: React, TypeScript, Vite, FastAPI.
- Confirm root conventions, environment handling, lint/test commands.
- Verify the starter frontend and backend health endpoint.
- Do not add provider SDKs, database, auth, or agent frameworks in this plan.

## Drift check
```powershell
git status --short
node --version
npm --version
py -3.11 --version
Test-Path frontend/package.json
Test-Path backend/requirements.txt
```
Expected: clean or understood working tree; required runtimes and files present. Stop if assumptions fail.

## Step groups and commits
1. Inspect scaffold and verify frontend dependency install/build — `001: verify frontend foundation`.
2. Create/activate backend venv, install requirements, run health endpoint and tests — `001: verify backend foundation`.
3. Update setup documentation with observed results — `001: document verified local setup`.

## Acceptance criteria
- Frontend installs and builds.
- Backend installs and `/health` returns a structured healthy response.
- `.env.example` contains placeholders only.
- No secrets are committed.

## Verification
```powershell
cd frontend; npm install; npm run build
cd ../backend; py -3.11 -m venv .venv; .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest
```

## Completion record
- Status: Done
- Commits: e5ef54b (verify frontend foundation), plus setup docs update
- Verification: Frontend built successfully (`npm run build`), Backend pytest passed (1 passed in 0.34s)
- Notes: Node v24.13.1, npm 11.8.0, Python 3.11.9 verified. Removed unused imports in frontend/src/App.tsx.
