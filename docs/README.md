# AI Resume Optimizer — План розробки

## Загальний огляд

Full-stack SaaS для оптимізації резюме під вакансії за допомогою AI.

**Стек:** Next.js 14 App Router · FastAPI · PostgreSQL · Redis · ARQ · FAISS · Stripe

---

## Статус кроків

| Крок | Назва | Статус |
|------|-------|--------|
| [Step 1](./step1.md) | Фундамент проекту та автентифікація | ✅ Виконано |
| [Step 2](./step2.md) | Моделі бази даних та міграції | ✅ Виконано |
| [Step 3](./step3.md) | Backend API, Services та Redis Session | ✅ Виконано |
| [Step 4](./step4.md) | AI Модуль та Model Routing | ✅ Виконано |
| [Step 5](./step5.md) | Білінг: Stripe + Plan Management | ⬜ Наступний |
| [Step 6](./step6.md) | Frontend: Фундамент, Design System, Layout | ⬜ Заплановано |
| [Step 7](./step7.md) | Frontend: Wizard сторінки та Result Page | ⬜ Заплановано |
| [Step 8](./step8.md) | AI розширення (Senior-рівень) | ⬜ Заплановано |

---

## Архітектура після всіх кроків

```
backend/app/
├── core/
│   ├── config.py          # Pydantic Settings
│   ├── security.py        # JWT create/verify
│   ├── database.py        # async SQLAlchemy
│   ├── cache.py           # Redis client
│   ├── storage.py         # Supabase Storage
│   └── rate_limit.py      # Redis rate limiter
├── models/
│   ├── user.py
│   ├── resume.py
│   ├── job.py
│   ├── result.py
│   └── subscription.py
├── repositories/
│   ├── base.py
│   ├── resume_repo.py
│   └── result_repo.py
├── schemas/
│   ├── auth.py
│   ├── resume.py
│   ├── job.py
│   ├── result.py
│   └── subscription.py
├── api/v1/
│   ├── auth.py            # POST /auth/google, /auth/refresh
│   ├── resume.py          # POST /upload-resume, GET /resumes
│   ├── job.py             # POST /jobs, GET /jobs/{id}
│   ├── optimize.py        # POST /optimize-resume
│   ├── tasks.py           # GET /tasks/{id}/status
│   ├── export.py          # GET /results/{id}/export
│   ├── billing.py         # Stripe checkout + webhook
│   ├── rag.py             # POST /rag/ask
│   ├── tests.py           # POST /generate-tests
│   └── logs.py            # POST /logs/analyze
├── services/
│   ├── resume_service.py
│   ├── job_service.py
│   ├── session_service.py
│   └── export_service.py
├── ai_module/
│   ├── router.py          # TASK_MODEL_MAP
│   ├── client.py          # unified LLM client + call_llm_structured
│   ├── parsers.py
│   ├── analyzer.py
│   ├── optimizer.py
│   ├── generators.py
│   ├── test_generator.py
│   └── log_analyzer.py
├── agents/                # Step 8
│   ├── base.py
│   ├── analyzer.py
│   ├── writer.py
│   ├── reviewer.py
│   └── orchestrator.py
├── rag/                   # Step 8
│   ├── embeddings.py
│   ├── indexer.py
│   ├── retriever.py
│   └── qa.py
├── billing_module/        # Step 5
│   ├── plans.py
│   ├── stripe.py
│   ├── webhook.py
│   └── usage.py
├── workers/
│   └── ai_worker.py
└── main.py

frontend/
├── app/
│   ├── (auth)/login/
│   ├── (app)/
│   │   ├── layout.tsx
│   │   ├── dashboard/
│   │   ├── resume/upload/
│   │   ├── job/
│   │   ├── optimize/[taskId]/
│   │   ├── results/[id]/
│   │   ├── results/[id]/export/
│   │   └── billing/
│   ├── api/auth/[...nextauth]/
│   └── middleware.ts
├── components/
│   ├── ui/               # Button, Card, Badge, ProgressBar, MatchScore
│   ├── layout/           # Sidebar, BottomNav
│   ├── resume/           # UploadZone
│   ├── result/           # ResultComparison, PremiumBlock
│   └── shared/           # TaskPoller
└── lib/
    ├── api.ts
    ├── auth.ts
    └── hooks/
        └── useTaskStatus.ts
```

---

## Model Routing (TASK_MODEL_MAP)

| Task | FREE | PAID |
|------|------|------|
| parse_resume | mistral-7b | mistral-7b |
| extract_skills | mistral-7b | mistral-7b |
| analyze_job | mistral-7b | gpt-4o-mini |
| gap_analysis | — | gpt-4o-mini |
| rewrite_resume | — | claude-sonnet-4-5 |
| cover_letter | — | claude-sonnet-4-5 |
| interview_prep | — | gpt-4o |

---

## Multi-Agent Flow (Step 8)

```
Request
    │
    ▼
AnalyzerAgent          → parse resume + analyze job + gap analysis
    │
    ▼
WriterAgent (PAID)     → rewrite resume + cover letter + interview Q&A
    │
    ▼
ReviewerAgent (PAID)   → quality check + suggestions
    │
    ▼
Result saved to DB
```

---

## RAG Pipeline (Step 8)

```
User question
    │
    ▼
Collect texts (resume + job + result)
    │
    ▼
Chunk text (500 words, 50 overlap)
    │
    ▼
OpenAI embeddings → FAISS index
    │
    ▼
Semantic search (top-5 chunks)
    │
    ▼
LLM answer (gpt-4o-mini)
    │
    ▼
{ answer, sources }
```

---

## ENV змінні — повний список

```env
# Database
DATABASE_URL=postgresql+asyncpg://...

# Redis
REDIS_URL=redis://localhost:6379

# Auth
SECRET_KEY=...
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7

# AI Providers
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
OPENROUTER_API_KEY=sk-or-...

# Storage
SUPABASE_URL=...
SUPABASE_KEY=...

# Stripe
STRIPE_SECRET_KEY=sk_test_...
STRIPE_PUBLISHABLE_KEY=pk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
STRIPE_PRICE_ID=price_...

# RAG
FAISS_INDEX_DIR=/tmp/rag
```

```env
# Frontend (.env.local)
NEXTAUTH_SECRET=...
NEXTAUTH_URL=http://localhost:3000
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
BACKEND_URL=http://localhost:8000
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000
NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=pk_test_...
```
