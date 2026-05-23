# Trust & Safety Campaign Review System

An AI-assisted campaign review system for a crowdfunding platform. Reviewers see AI risk analysis, deterministic rule flags, and a structured decision panel. Every decision is logged. AI recommends — humans approve.

## One-Command Demo

**Prerequisites:** Python 3.11+. Node.js is not required — the built frontend is included.

```bash
# 1. Install Python dependencies (once)
cd backend
pip install -r requirements.txt

# 2. Seed the database
python seed.py

# 3. Start the server
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000** — the same server serves the full UI and all API endpoints.

> **Windows users:** replace `python` with `py` if that's your Python launcher.

### What you'll see

| URL | Description |
|---|---|
| `http://localhost:8000/` | Campaign review queue — 4 campaigns sorted by risk |
| `http://localhost:8000/campaigns/camp_001/` | Low-risk verified NGO |
| `http://localhost:8000/campaigns/camp_002/` | High-risk: duplicate media, payout mismatch, prior fraud flag |
| `http://localhost:8000/campaigns/camp_003/` | Ambiguous political/humanitarian — escalated |
| `http://localhost:8000/campaigns/camp_004/` | Clear fraud: coordinated self-funding, fabricated beneficiary |
| `http://localhost:8000/eval/` | Evaluation metrics: override rate, confidence calibration |
| `http://localhost:8000/debug/` | Hidden debug view: raw DB, per-agent outputs, dup scores |
| `http://localhost:8000/docs` | FastAPI interactive docs |

---

## About the AI Provider

**The system runs fully without any API key.** By default it uses `FixtureProvider`, which returns deterministic, schema-valid structured output pre-keyed to each campaign ID. This is a deliberate prototyping pattern: the full pipeline — orchestration, agent outputs, audit trail, evaluation metrics — is exercised and observable without API cost or flakiness. Every AI analysis includes `"mocked": true` to make this explicit.

To use a live OpenAI model instead:

```bash
export OPENAI_API_KEY=sk-...
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Then click **Re-run** on any campaign detail page. The same agent functions and orchestrator run; only the provider changes. `"mocked": false` appears on live analyses, and the evaluation view tracks the split.

---

## Architecture Summary

```
Request → Deterministic rules (always) → AI agents (provider-swappable) → Human review
```

- **Deterministic rules** (`backend/deterministic.py`): exact media duplicate, prior account flags, payout velocity, country mismatch — auditable, no model cost.
- **AI orchestration** (`backend/ai/`): 5 typed agent functions (summarizer, policy classifier, duplicate detector, fraud analyzer, escalation advisor) + coordinator that merges into one `{ risk_score, risk_factors[], recommended_action, confidence }`.
- **Human decision** (`/api/reviews/{id}`): approve / reject / escalate + notes + optional override reason. Every divergence from AI recommendation is stored with reason.
- **Audit log**: append-only, every actor (system / ai / human) recorded.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full production scaling path (Postgres + pgvector + Docker + async queues + observability).

---

## Rebuilding the Frontend (optional)

The built frontend (`frontend/out/`) is committed so no Node.js is needed to run the demo. To rebuild after UI changes:

```bash
cd frontend
npm install
npm run build      # outputs to frontend/out/ — FastAPI picks it up automatically
```

Requires Node.js 18+.

---

## Project Structure

```
backend/
  main.py               FastAPI app — serves API + static frontend
  models.py             SQLAlchemy models (5 tables)
  database.py           SQLite engine + session
  deterministic.py      Rules-based flag engine (no AI)
  fixtures.py           Fixture data for FixtureProvider
  seed.py               Seeds 4 demo campaigns with pre-loaded analyses
  ai/
    provider.py         LLMProvider interface — FixtureProvider + OpenAIProvider
    agents.py           5 agent functions + coordinator
    orchestrator.py     Pipeline: det rules → agents → coordinator → persist
    schemas.py          Pydantic models for every agent's output
  routers/
    campaigns.py        GET /api/campaigns, GET /api/campaigns/{id}, POST /analyze
    reviews.py          POST /api/reviews/{id}
    audit.py            GET /api/audit/{id}
    eval.py             GET /api/eval/metrics
    debug.py            GET /api/debug/full

frontend/
  app/
    page.tsx            Campaign queue
    campaigns/[id]/     Campaign detail (AI panel, det flags, review panel, audit)
    eval/               Evaluation metrics view
    debug/              Hidden debug JSON inspector
  components/           AIPanel, DeterministicPanel, ReviewPanel, AuditTimeline, …
  out/                  Pre-built static export (committed — no Node.js needed to run)

docs/
  ARCHITECTURE.md       Human/AI boundary, det-vs-AI decisions, production scaling
```
