# Wayfarer — Multi-Agent Travel Planning Assistant

An agent-ready project scaffold for a travel research and itinerary application. The repository includes product requirements, design rules, numbered implementation plans, agent instructions, a runnable frontend starter, and a FastAPI backend starter.

> **Current status:** planning/scaffold phase. The starter UI and health endpoint are functional; live travel-provider integrations and production multi-agent workflow are planned milestones, not implemented capabilities yet.

## Quick start

### Requirements
- Node.js 20+ and npm
- Python 3.11+
- Git

### Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open the local URL printed by Vite.

### Backend
```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Health check: `http://localhost:8000/health`

### Environment
Copy `.env.example` to `backend/.env` and fill values only when implementing integrations. Never commit secrets. The starter runs without provider credentials.

## Repository map
- `AGENTS.md`, `CLAUDE.md`: coding-agent operating rules.
- `PRD.md`, `PRODUCT.md`: product source of truth.
- `DESIGN.md`: visual system and UX requirements.
- `plans/`: numbered milestones and implementation plans.
- `frontend/`: React + TypeScript + Vite starter.
- `backend/`: FastAPI starter and future agent/provider boundaries.
- `prompts/MASTER_AGENT_PROMPT.md`: paste into Claude Code to begin.
- `docs/`: architecture and provider decision records.

## Milestone execution
Start with `plans/PLANS.md`. Execute one plan at a time. Do not skip drift checks or commit unverified work. The plan index is the status source of truth.

## Data honesty
The current dashboard uses illustrative demo copy only. It does not query live flight, hotel, or attraction inventory. Live results must only be added through provider adapters and must show provider, timestamp, currency, and freshness.

## Product boundary
V1 researches and plans. It does not book, pay, issue tickets, cancel reservations, or guarantee availability.
