# AI Resume Optimizer — Backend Service

A FastAPI service that turns a raw resume and a target job description into a structured optimization package — gap analysis, rewritten resume, cover letter, and interview Q&A — using a multi-agent LLM pipeline with schema-validated outputs and async task execution.

---

## Key Features

- **Multi-agent LLM pipeline** — Analyzer → Writer → Reviewer chain with shared context, executed asynchronously by an ARQ worker.
- **Structured outputs** — every LLM call is validated against Pydantic v2 schemas; malformed responses are repaired through bounded self-correction retries.
- **Cost-aware model routing** — task-to-model mapping (`mistral-7b`, `gpt-4o-mini`, `gpt-4o`, `claude-sonnet-4-5`) with plan gating that returns HTTP 402 instead of silently downgrading.
- **Deterministic deduplication** — results are keyed by `sha256(resume_hash + job_hash)` and cached in Redis for 7 days, skipping the AI pipeline on identical inputs.
- **RAG Q&A** — per-user FAISS index over resume + job + optimization output, queried with OpenAI embeddings and `gpt-4o-mini`.
- **Resume parsing** — PDF, DOCX, and plain text ingestion with normalized entity extraction.
- **JWT auth** — Google OAuth token exchange, stateless authorization on every request.
- **Stripe billing** — Checkout, Customer Portal, and signature-verified webhooks driving plan state (Free / Paid).
- **Rate limiting & plan enforcement** — daily request quotas per plan, enforced at the dependency layer.
- **Layered architecture** — domain / application / infrastructure separation with Protocol-based ports for testability.

---

## Architecture

```
                ┌──────────────┐
   HTTP ──▶     │  FastAPI     │   thin routers, no business logic
                │  api/v1/     │
                └──────┬───────┘
                       │ Depends()
                ┌──────▼───────┐
                │  Use Cases   │   orchestrate domain logic
                │ application/ │
                └──┬────────┬──┘
                   │        │
        ┌──────────▼──┐  ┌──▼─────────────┐
        │ Domain      │  │ Infrastructure │
        │ entities,   │  │ SQLAlchemy,    │
        │ ports,      │  │ Redis, LLM     │
        │ services    │  │ adapters       │
        └─────────────┘  └────────┬───────┘
                                  │
                          ┌───────▼────────┐
                          │  ARQ worker    │
                          │  (Redis queue) │
                          └───────┬────────┘
                                  │
                  ┌───────────────▼───────────────┐
                  │     AgentOrchestrator         │
                  │  Analyzer → Writer → Reviewer │
                  └───────────────┬───────────────┘
                                  │
                       ┌──────────▼──────────┐
                       │ call_llm_structured │
                       │  schema validation  │
                       │  + retry loop       │
                       └─────────────────────┘
```

**Request flow (synchronous):** router → use case → domain ports → infrastructure adapters → response DTO.

**Optimization flow (asynchronous):**
1. `POST /optimize` resolves resume + job from the DB, computes the dedup key, enqueues an ARQ job, and returns `{task_id, result_id}` immediately.
2. The worker checks the dedup cache. On hit, it copies the cached result. On miss, it builds an `AgentContext` and runs the orchestrator.
3. **AnalyzerAgent** — parses the resume, analyzes the job, runs gap analysis. Mandatory; raises on failure.
4. **WriterAgent** — rewrites the resume, drafts a cover letter, generates interview Q&A. Best-effort; isolated failures don't abort the run.
5. **ReviewerAgent** — QA pass; if `quality_score < 60`, suggestions are merged back into the result.
6. The result is persisted to Postgres (`Result.status = completed`) and written to the 7-day Redis cache.
7. The client polls `GET /tasks/{id}/status` until `completed` or `failed`, then fetches `GET /tasks/{id}/result`.

---

## Tech Stack

| Layer            | Choice                                                    |
| ---------------- | --------------------------------------------------------- |
| API framework    | FastAPI, Pydantic v2, Uvicorn                             |
| Language         | Python 3.11+                                              |
| LLM providers    | OpenAI (`gpt-4o`, `gpt-4o-mini`), Anthropic (`claude-sonnet-4-5`), OpenRouter (`mistral-7b`) |
| Embeddings & RAG | OpenAI `text-embedding-3-small`, FAISS                    |
| Database         | PostgreSQL 16, SQLAlchemy 2 (async), Alembic              |
| Cache & queue    | Redis 7, ARQ                                              |
| Billing          | Stripe (Checkout, Customer Portal, webhooks)              |
| Auth             | Google OAuth → JWT (HS256)                                |
| Packaging        | `uv` (lockfile-pinned)                                    |
| Infra            | Docker Compose for local Postgres + Redis                 |

---

## API Example

### `POST /api/v1/optimize`

Enqueue an optimization job for a previously uploaded resume and a saved job description.

**Request**

```http
POST /api/v1/optimize HTTP/1.1
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
Content-Type: application/json

{
  "resume_id": "8c4f1a2e-1b6d-4a9e-9c2f-7a3b1d4e5f60",
  "job_id":    "f1e2d3c4-b5a6-4978-8b7c-6a5d4e3f2a1b"
}
```

**Response — `202 Accepted`**

```json
{
  "task_id":   "01HZX7N4ABCDXYZ12345QWERTY",
  "result_id": "d1c2b3a4-9876-4321-abcd-ef0123456789",
  "status":    "pending"
}
```

### `GET /api/v1/tasks/{task_id}/result`

**Response — `200 OK`** (Paid plan, completed)

```json
{
  "result_id": "d1c2b3a4-9876-4321-abcd-ef0123456789",
  "status": "completed",
  "match_score": 78,
  "gap_analysis": {
    "missing_skills": ["Kubernetes", "gRPC"],
    "weak_areas":     ["leadership scope", "metrics ownership"],
    "strengths":      ["Python", "FastAPI", "Postgres"]
  },
  "optimized_resume": "…rewritten markdown…",
  "cover_letter":     "…tailored cover letter…",
  "interview_qa": [
    { "question": "Describe a time you scaled a service…",
      "answer":   "At Acme I owned the migration from…" }
  ],
  "model_usage": {
    "analyzer": "gpt-4o-mini",
    "writer":   "claude-sonnet-4-5",
    "reviewer": "gpt-4o-mini"
  },
  "cached": false
}
```

**Response — `402 Payment Required`** (Free plan requesting paid features)

```json
{
  "detail": {
    "error": "upgrade_required",
    "task":  "rewrite_resume",
    "required_plan": "PAID"
  }
}
```

---

## How It Works (data flow)

1. **Ingest** — `POST /resumes/upload` accepts PDF / DOCX / text. The file is parsed, normalized, and a SHA-256 `file_hash` is computed and stored.
2. **Job intake** — `POST /jobs` stores the job description and computes a `job_text_hash`.
3. **Dispatch** — `POST /optimize` builds the dedup key `sha256(file_hash + job_text_hash)`, persists a `Result` row with `status = pending`, and pushes a job to the ARQ queue on Redis.
4. **Cache check** — the worker looks up the dedup key. On hit, it returns the cached payload immediately and marks the result completed.
5. **Analysis** — the Analyzer agent calls `call_llm_structured` with the resume+job context against `ResumeParseSchema`, `JobAnalysisSchema`, and `GapAnalysisSchema`. Validation failures trigger up to 3 self-correction retries.
6. **Generation** — the Writer agent (Paid only) produces the rewritten resume, cover letter, and interview Q&A. Each sub-step is independently fault-tolerant.
7. **Review** — the Reviewer agent scores the output and merges remediation suggestions if quality is below threshold.
8. **Persist** — the worker writes the `Result` to Postgres and the dedup cache to Redis (TTL 7 days).
9. **Deliver** — the client polls task status and retrieves the structured payload through the `/tasks/{id}/result` endpoint, gated by plan.

---

## Engineering Focus

### Structured outputs
Every LLM-bound function defines a Pydantic schema for the expected response. The shared helper `call_llm_structured(prompt, schema, model)` parses raw model output, validates it against the schema, and returns a typed object — never a free-form string. Callers operate on dataclass-like values, not text blobs.

### Validation & self-correction
LLMs are non-deterministic, so validation is treated as a runtime concern, not a developer-time one. On `JSONDecodeError` or `ValidationError`, `call_llm_structured` re-issues the request with the validation error message appended to the prompt, up to a bounded retry count (3). This converts most format drift into a successful response without human intervention.

### Error handling
- **Domain errors** raise typed exceptions translated to HTTP responses by FastAPI exception handlers (e.g. `UpgradeRequired → 402`, `NotFound → 404`).
- **Provider errors** (timeouts, 5xx, rate limits) are caught at the adapter boundary; the orchestrator marks individual agents as failed without aborting the whole pipeline when the failure is non-mandatory.
- **Worker failures** mark the `Result` as `failed` with the error captured, so the client polling endpoint can return a meaningful status instead of hanging.
- **Webhook errors** — Stripe webhooks are signature-verified; processing is idempotent on `event.id`.

### Reliability of AI responses
- Schema validation + retry loop eliminates the most common failure mode (malformed JSON).
- Multi-agent decomposition keeps prompts small and focused — each call has a narrow contract, which improves both quality and validation pass rate.
- Reviewer agent acts as an automated QA layer: low-quality outputs trigger a remediation pass before being persisted.
- Deduplication cache makes the system idempotent for repeated identical requests, which protects against retry storms and reduces LLM spend.
- Long-running work runs in ARQ rather than the request thread, isolating provider latency from API latency.

### Operational concerns
- All Stripe SDK calls (sync) are dispatched through `asyncio.run_in_executor` to keep the event loop responsive.
- Plan enforcement lives in two layers: the `require_paid_plan` FastAPI dependency for HTTP gating, and `require_model(task, plan)` inside the AI module to prevent accidental paid-model usage on free accounts.
- Dependency injection via FastAPI `Depends()` wires concrete repositories into use cases — every use case is unit-testable with in-memory fakes.

---

## Setup Instructions

### Prerequisites
- Python 3.11+ and [`uv`](https://github.com/astral-sh/uv)
- Docker & Docker Compose
- API keys: OpenAI, Anthropic, OpenRouter, Google OAuth, Stripe

### 1. Configure environment

```bash
git clone <repo-url> ai_resume_optimizer
cd ai_resume_optimizer
cp backend/.env.example backend/.env
# Fill in: DATABASE_URL, REDIS_URL, SECRET_KEY,
#          GOOGLE_CLIENT_ID/SECRET, OPENAI_API_KEY,
#          ANTHROPIC_API_KEY, OPENROUTER_API_KEY,
#          STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET, STRIPE_PRICE_ID,
#          FAISS_INDEX_DIR
```

### 2. Start infrastructure

```bash
docker-compose up -d   # PostgreSQL 16 + Redis 7
```

### 3. Install, migrate, run the API

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Run the worker (separate terminal)

```bash
cd backend
uv run arq app.workers.ai_worker.WorkerSettings
```

### 5. (Optional) Forward Stripe webhooks locally

```bash
stripe listen --forward-to localhost:8000/api/v1/billing/webhook
# copy the printed whsec_… into STRIPE_WEBHOOK_SECRET
```

### 6. Verify

- Health: `curl http://localhost:8000/api/v1/health`
- OpenAPI: http://localhost:8000/docs

### Tests

```bash
cd backend
uv run pytest
```

---

## Future Improvements

- **OpenTelemetry tracing** across the API → worker → LLM call path, with per-agent spans and token-usage attributes.
- **Streaming responses** for the Writer agent over SSE / WebSocket, so clients can render partial output.
- **Provider failover** — automatic retry on a secondary LLM provider when the primary returns 5xx or rate limits.
- **Embedding cache** keyed by chunk hash to avoid re-embedding unchanged resume sections.
- **Prompt versioning & evals** — pinned prompt revisions with offline evaluation against a golden dataset before rollout.
- **Per-tenant rate limits** at the gateway layer (Redis token bucket) in addition to plan-level daily quotas.
- **Structured audit log** for every LLM call (prompt hash, model, tokens, latency, validation outcome) for cost attribution and regression analysis.
