# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI Resume Optimizer is a full-stack SaaS MVP that helps job seekers optimize resumes for specific job descriptions using AI. Core features: resume parsing, job analysis, gap analysis, resume rewriting, cover letter generation, interview Q&A, RAG Q&A — with a Freemium model (Free / $19/mo Pro).

## Development Commands

### Backend (FastAPI)

```bash
# Start infrastructure (PostgreSQL 16 + Redis 7)
docker-compose up -d

# Install dependencies
cd backend && pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start dev server (port 8000)
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Start ARQ worker (separate terminal)
python -m arq app.workers.ai_worker.WorkerSettings

# Run tests
pytest tests/
```

### Frontend (Next.js 14)

```bash
cd frontend
npm install
npm run dev       # http://localhost:3000
npm run build
npm run lint
```

### Environment Setup

Copy `backend/.env.example` to `backend/.env` and fill in:
- `DATABASE_URL` / `REDIS_URL` — use defaults from `docker-compose.yml`
- `SECRET_KEY` — JWT signing secret
- `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` — Google OAuth
- `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `OPENROUTER_API_KEY` — LLM providers
- `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PRICE_ID` — Stripe billing
- `FAISS_INDEX_DIR` — RAG index storage dir (default `/tmp/rag`)

Frontend uses `frontend/.env.local` with `NEXTAUTH_SECRET`, `NEXTAUTH_URL`, `GOOGLE_CLIENT_ID/SECRET`, `NEXT_PUBLIC_BACKEND_URL`.

---

## Backend Architecture

### Layered structure

```
app/
├── domain/          # Pure business logic — no frameworks
│   ├── entities/    # Dataclasses: ResumeEntity, JobEntity, ResultEntity, UserEntity
│   ├── ports/       # Protocol interfaces: IResumeRepository, ICacheService, ILLMClient…
│   └── services/    # Pure functions: matching.py, deduplication.py
├── application/
│   ├── use_cases/   # Orchestrate domain logic: OptimizeResumeUseCase, UploadResumeUseCase…
│   └── services/    # ai_pipeline.py (superseded by agents/ in Step 8)
├── infrastructure/
│   ├── db/repositories/   # SQLAlchemy impls of domain ports (ORM → Entity mappers)
│   ├── cache/             # RedisCacheService
│   └── ai/                # LLMClientAdapter
├── api/v1/          # Thin FastAPI routers — delegate to Use Cases or services
├── models/          # SQLAlchemy ORM models (User, Resume, Job, Result, Subscription)
├── schemas/         # Pydantic v2 request/response DTOs
├── repositories/    # Legacy BaseRepository[T] — still used by billing/auth/rag
├── services/        # Legacy service layer: export, session, resume/job parsing
├── ai_module/       # LLM pipeline functions + model routing
├── agents/          # Multi-agent pipeline (Step 8)
├── rag/             # RAG pipeline: embeddings, FAISS indexer, retriever, qa (Step 8)
├── billing_module/  # Stripe: checkout, portal, webhook, plans
└── workers/         # ARQ task worker
```

### Request flow

**HTTP requests:** `api/v1/` router → `api/dependencies.py` (builds Use Case) → `application/use_cases/` → `infrastructure/` repos + cache

**Optimization task:** `POST /optimize` → `OptimizeResumeUseCase.execute()` → `enqueue_optimize_task()` → ARQ worker → `AgentOrchestrator.run()` → Analyzer → Writer → Reviewer → save result to DB + cache

### AI Model routing (`app/ai_module/router.py` — `TASK_MODEL_MAP`)

| Task | FREE | PAID |
|------|------|------|
| parse_resume, extract_skills | mistral-7b (OpenRouter) | mistral-7b |
| analyze_job | mistral-7b | gpt-4o-mini |
| gap_analysis | — (402) | gpt-4o-mini |
| rewrite_resume, cover_letter | — (402) | claude-sonnet-4-5 |
| interview_prep | — (402) | gpt-4o |

FREE-plan tasks that require PAID return HTTP 402. `require_model(task, plan)` raises it automatically.

### `call_llm_structured` (`app/ai_module/client.py`)

Calls LLM, validates response against a Pydantic schema. Retries up to 3 times on `JSONDecodeError` / `ValidationError`, feeding the error back to the model for self-correction.

### Multi-agent pipeline (`app/agents/`)

`AgentOrchestrator` runs three agents sequentially:
1. **AnalyzerAgent** — parse resume + analyze job + gap analysis. **Mandatory** — raises on failure.
2. **WriterAgent** — PAID only: rewrite resume, cover letter, interview Q&A. Best-effort.
3. **ReviewerAgent** — PAID only: QA review via `call_llm_structured`; merges suggestions into improvements if `quality_score < 60`. Best-effort.

`AgentContext` is a dataclass passed through the chain — agents read from it and write results back.

### RAG pipeline (`app/rag/`)

`POST /api/v1/rag/ask` → `rag_ask(question, user_id, resume_id, job_id, db)`:
1. Collects resume text + parsed_data + job text + optimized result from DB
2. Loads FAISS index from disk (`FAISS_INDEX_DIR/{user_id}/`) or builds it from scratch
3. Embeds query with `text-embedding-3-small`, retrieves top-5 chunks
4. Generates answer via `gpt-4o-mini` with retrieved context

### Async task pipeline (`app/workers/ai_worker.py`)

ARQ worker entry point: `optimize_resume_task(ctx, result_id, user_plan)`
1. Checks dedup cache (`result_cache_key(resume.file_hash, job.job_text_hash)`) — returns early if hit
2. Builds `AgentContext`, runs `AgentOrchestrator`
3. Saves result to DB (`Result.status = completed`) and writes to 7-day cache

### Stripe billing (`app/billing_module/`)

- `stripe_client.py` — `create_checkout_session`, `create_billing_portal_session`; all Stripe SDK calls wrapped in `asyncio.run_in_executor` to avoid blocking the event loop
- `webhook.py` — handles 4 events: `checkout.session.completed`, `customer.subscription.updated/deleted`, `invoice.payment_failed`
- `plans.py` — `Plan` enum (FREE/PAID), `PLAN_CONFIG` with daily request limits

### Key patterns

- **Dependency injection:** `api/dependencies.py` wires infrastructure adapters into Use Cases via FastAPI `Depends()`
- **Plan gating:** `require_paid_plan` dependency raises HTTP 402 for FREE users on export endpoints; `require_model()` raises 402 inside the AI module
- **Deduplication:** results are cached by `sha256(resume_hash + job_hash)` — identical resume+job pairs skip the AI pipeline
- **Session state:** wizard progress (`resume_id`, `job_id`) stored in Redis with 24h TTL via `session_service.py`

---

## Frontend Architecture

### Route groups

- `(auth)/login/` — Google OAuth via NextAuth, exchanges token with backend `/auth/google`
- `(app)/` — server-side session guard (`getServerSession` → redirect to `/login`); renders Sidebar + main content

### Wizard flow

`/resume/upload` → `/job` → `/optimize/[taskId]` → `/results/[id]` → `/results/[id]/export`

State between wizard steps is persisted in `localStorage` (`resume_id`, `session_id`).

### Key files

- `lib/api.ts` — typed API client; `ApiError` (non-2xx), `UpgradeRequiredError` (402); all endpoints typed
- `lib/auth.ts` — NextAuth config with Google provider + backend JWT exchange
- `lib/hooks/useTaskStatus.ts` — TanStack Query polling every 2s until `completed`/`failed`
- `components/Providers.tsx` — wraps the entire app: `SessionProvider` + `QueryClientProvider` + Sonner `Toaster`

### Plan gating on the frontend

- `result.upgrade_required` (from API) → `PremiumBlock` overlay on results page
- `session?.user.plan === "PAID"` → enables export buttons and Stripe portal

### Shared components

| Component | Location | Purpose |
|-----------|----------|---------|
| `Button` | `components/ui/` | 4 variants, loading spinner |
| `Card` | `components/ui/` | surface container, hover variant |
| `Badge` | `components/ui/` | 5 variants incl. `premium` |
| `ProgressBar` | `components/ui/` | animated pulse option |
| `MatchScore` | `components/ui/` | SVG ring, threshold colours |
| `UploadZone` | `components/resume/` | drag & drop + file picker |
| `ResultComparison` | `components/result/` | split view desktop / tabs mobile, line diff |
| `PremiumBlock` | `components/result/` | blur overlay + upgrade CTA |
| `TaskPoller` | `components/shared/` | polls `useTaskStatus`, animates processing steps |
| `WizardSteps` | `components/shared/` | 4-step breadcrumb |

---

## API Reference

All routes prefixed `/api/v1/`:

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/auth/google` | — | Exchange Google token for JWT |
| GET | `/auth/me` | ✓ | Current user + plan |
| POST | `/resumes/upload` | ✓ | Upload PDF/DOCX or text paste |
| GET | `/resumes` | ✓ | List user's resumes |
| GET | `/resumes/{id}` | ✓ | Get single resume |
| POST | `/jobs` | ✓ | Create job description |
| GET | `/jobs/{id}` | ✓ | Get job |
| POST | `/optimize` | ✓ | Enqueue optimization → `{task_id, result_id}` |
| GET | `/tasks/{id}/status` | ✓ | Poll: `pending\|processing\|completed\|failed` |
| GET | `/tasks/{id}/result` | ✓ | Fetch AI output (plan-gated) |
| GET | `/results/{id}/export` | PAID | PDF/DOCX download (`?format=pdf\|docx`) |
| GET | `/billing/status` | ✓ | Plan + usage + subscription info |
| POST | `/billing/checkout` | ✓ | Create Stripe Checkout Session |
| POST | `/billing/portal` | ✓ | Create Stripe Customer Portal session |
| POST | `/billing/webhook` | — | Stripe webhook (signature-verified) |
| POST | `/rag/ask` | ✓ | RAG Q&A over resume + job context |
| POST | `/generate-tests` | ✓ | AI test-case generation from OpenAPI schema |
| POST | `/logs/analyze` | ✓ | AI log analysis → structured report |
| GET | `/health` | — | Health check |

---

## Implementation Status

- ✅ Step 1: Project scaffold — NextAuth, Google OAuth, middleware, login page
- ✅ Step 2: Database — SQLAlchemy models, Alembic migrations, repositories
- ✅ Step 3: Backend API — all CRUD endpoints, JWT auth, rate limiting
- ✅ Step 4: AI module — LLM pipeline, model routing, parsers, optimizer, generators, ARQ worker
- ✅ Step 5: Stripe billing — Checkout, Portal, Webhook, plan management, `require_paid_plan`
- ✅ Step 6: Frontend foundation — design system, 5 UI components, Sidebar/BottomNav, `lib/api.ts`, Dashboard
- ✅ Step 7: Frontend wizard — upload, job, optimize, results, export, billing pages; TanStack Query, Sonner
- ✅ Step 8: AI extensions — RAG pipeline (FAISS), multi-agent (Analyzer/Writer/Reviewer), `call_llm_structured`, test-gen + log-analysis endpoints
