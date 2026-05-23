# Architecture — Trust & Safety Campaign Review System

## Core Design Principle

**AI recommends. Humans decide.**

Every irreversible action (approving or rejecting a campaign) is gated behind a human reviewer. The AI pipeline produces a structured recommendation with a confidence score and per-factor explanations — it never mutates campaign status directly. The reviewer sees the recommendation, agrees or overrides, and their decision plus reasoning is stored for calibration. This is not a limitation of the prototype; it is the intended production design.

---

## Two-Layer Analysis Pipeline

```
Campaign submitted
        │
        ▼
┌──────────────────────────┐
│  Deterministic Rules     │  ← Always runs, no model involved
│  (deterministic.py)      │
│  • Exact media duplicate │
│  • Prior account flags   │
│  • Payout velocity       │
│  • Country mismatch      │
└──────────┬───────────────┘
           │  det_flags passed to coordinator
           ▼
┌──────────────────────────┐
│  AI Agent Pipeline       │  ← Provider-swappable (fixture or live)
│  (ai/agents.py)          │
│  • Summarizer            │
│  • Policy classifier     │
│  • Duplicate detector    │
│  • Fraud analyzer        │
│  • Escalation advisor    │
│  • Coordinator           │  ← merges all outputs
└──────────┬───────────────┘
           │  AIAnalysis stored in DB
           ▼
┌──────────────────────────┐
│  Human Reviewer          │
│  • Sees recommendation   │
│  • Approves / rejects /  │
│    escalates + notes     │
│  • Override reason if    │
│    disagreeing with AI   │
└──────────┬───────────────┘
           │  Review + ReviewerFeedback stored
           ▼
     AuditLog entry
```

### Why two layers?

Deterministic rules handle the clearest cases — exact content duplication, known-bad accounts, obvious payout anomalies — with zero model cost and full auditability. A rule either fires or doesn't; there is no confidence interval. AI handles everything the rules cannot: semantic similarity, policy nuance, regional context, and cases where multiple weak signals combine into meaningful risk. Keeping these layers separate means deterministic failures are debuggable without touching the model, and model changes do not silently affect rule behavior.

---

## AI Provider Design

```python
# ai/provider.py

class FixtureProvider:   # default — mocked = True
    def complete(self, agent_name, system_prompt, user_message, response_model): ...

class OpenAIProvider:    # activated when OPENAI_API_KEY is set — mocked = False
    def complete(self, agent_name, system_prompt, user_message, response_model): ...
```

`FixtureProvider` returns pre-baked, schema-valid structured output keyed by `campaign_id` and `agent_name`. This is a standard AI-prototyping pattern: the full system — UI, pipeline, audit trail, evaluation metrics — can be demoed and evaluated without any API cost or network dependency. The `mocked: true` field on every analysis record makes the provider source explicit in both the API and the UI.

`OpenAIProvider` is activated by setting `OPENAI_API_KEY`. It uses `gpt-4o-mini` with `response_format: json_object` and calls the same `complete()` interface, so every agent function and the orchestrator are provider-agnostic.

The `mocked` field persists to the database, surfaced in the evaluation view as "mocked vs live" count, enabling fair comparison of override rates across provider types.

---

## Data Model

```
campaigns          — source-of-truth campaign record
ai_analyses        — one per analysis run; stores all agent outputs + coordinator result
reviews            — one per human decision; captures decision, notes, override reason
reviewer_feedback  — structured capture of agreed_with_ai + disagreement reasons
audit_logs         — append-only log of every action (system / ai / human)
```

All tables use SQLite in this prototype. The schema is SQLAlchemy declarative with no SQLite-specific types, so the migration path to PostgreSQL is `create_engine("postgresql://...")` plus one `alembic upgrade head`.

---

## Production Scaling Path

### Database → PostgreSQL + pgvector

```
SQLite (now)  →  PostgreSQL (production)
                 + pgvector extension for campaign embeddings
```

Campaign text is embedded at submission time using a small, fast model (e.g., `text-embedding-3-small`). Duplicate detection shifts from the current fixture/LLM approach to a real vector similarity query:

```sql
SELECT id, title, 1 - (embedding <=> $query_embedding) AS similarity
FROM campaigns
WHERE status != 'rejected'
ORDER BY embedding <=> $query_embedding
LIMIT 10;
```

The `pgvector` HNSW index makes this sub-10ms at millions of campaigns.

### Analysis Pipeline → Async Queue

```
HTTP POST /analyze  →  enqueue job (Redis / SQS)
                       ↓
                    Worker process runs orchestrator
                       ↓
                    Result written to DB
                       ↓
                    Webhook / WebSocket notifies reviewer UI
```

Synchronous analysis (current) is fine for the demo but blocks the request for the duration of all LLM calls. In production, the orchestrator runs as a Celery task or Lambda function. The review UI polls or subscribes via WebSocket for the result.

### Containerisation → Docker + Compose

```yaml
services:
  api:     # FastAPI — stateless, horizontally scalable
  worker:  # Celery — runs orchestrator tasks
  db:      # PostgreSQL + pgvector
  redis:   # Celery broker + result backend
```

The frontend is served as static files from a CDN (CloudFront / Cloudflare), not by the API process — the co-serving pattern in this prototype is for demo simplicity only.

### AI Providers in Production

| Agent | Current | Production |
|---|---|---|
| Summarizer | FixtureProvider / GPT-4o-mini | Claude Haiku (cost-efficient, high throughput) |
| Policy classifier | FixtureProvider / GPT-4o-mini | Fine-tuned classifier on platform policy violations |
| Duplicate detector | FixtureProvider / GPT-4o-mini | pgvector cosine similarity + LLM for borderline cases |
| Fraud analyzer | FixtureProvider / GPT-4o-mini | Rule ensemble + LLM for narrative synthesis |
| Coordinator | FixtureProvider / GPT-4o-mini | Claude Sonnet (reasoning quality matters here) |

### Observability

```
OpenTelemetry traces  →  analysis latency per agent, end-to-end pipeline time
Prometheus metrics    →  override_rate, agreement_rate, confidence_by_bin (drift detection)
Grafana dashboards    →  per-model and per-policy-category breakdown
Alerting              →  PagerDuty if override_rate > 40% in rolling 24h window
```

The `mocked` field on every analysis and the `agreed_with_ai` field on reviewer feedback are intentionally designed for this pipeline: they let you compute AI/human agreement rates broken down by provider, model version, or prompt version — the minimum signal needed to know whether a model update improved or degraded real-world accuracy.

---

## What This Prototype Deliberately Omits

| Concern | Production approach | Notes |
|---|---|---|
| Authentication | OAuth2 / SSO for reviewer login | Reviewer ID is a free-text field in demo |
| Campaign submission API | Validated intake endpoint with rate limiting | Campaigns seeded directly for demo |
| Real media hashing | Perceptual hash (pHash) + vector search | URLs used as proxies in fixtures |
| Streaming analysis | WebSocket progress updates | Synchronous response in demo |
| Multi-tenant isolation | Row-level security in Postgres | Single-tenant SQLite in demo |
| /debug protection | Auth middleware or IP allowlist | Exposed openly in demo |
