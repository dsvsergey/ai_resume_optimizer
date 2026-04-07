# AI Resume Optimizer — Project Context

## Project Overview

**AI Resume Optimizer** is a SaaS MVP that helps job seekers optimize their resumes for specific job descriptions using AI. The product provides:

1. **Resume upload & parsing** (PDF/DOCX with OCR support)
2. **Job description analysis** (skill extraction, keyword matching)
3. **AI-powered optimization** (resume rewriting, gap analysis, skill matching)
4. **Cover letter generation**
5. **Interview Q&A preparation**
6. **Freemium monetization** via Stripe ($19/mo Pro plan)

### Architecture

```
Frontend:  Next.js 14 (App Router) + Tailwind CSS + shadcn/ui + TanStack Query + NextAuth.js
Backend:   FastAPI + async SQLAlchemy + PostgreSQL + Redis + ARQ (task queue)
AI:        Multi-provider routing (OpenAI, Anthropic, OpenRouter) based on user plan
Storage:   Supabase Storage (S3-compatible) for resume files
Billing:   Stripe (Checkout + Webhooks + Customer Portal)
```

### Key Design Decisions

- **Dark mode by default** (Linear/Stripe/Notion aesthetic, `#0f0f0f` base)
- **Async AI pipeline** via ARQ + Redis polling (AI calls take 5–30s)
- **Model tiering** by plan: Free uses cheap models (mistral-7b), Pro uses GPT-4o / Claude Sonnet
- **Redis session** for wizard state persistence (24h TTL)
- **Result caching** by `(resume_hash + job_hash)` pair (7d TTL)
- **Preview/blurred content** for free users to drive conversions

---

## Directory Structure (Planned)

This project is currently in the **planning/specification phase**. No code has been implemented yet. The following structure is defined in the documentation:

```
ai-resume-optimizer/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # Route handlers (auth, resume, job, optimize, tasks, export, billing)
│   │   ├── models/          # SQLAlchemy ORM models (User, Resume, Job, Result, Subscription)
│   │   ├── schemas/         # Pydantic v2 request/response schemas
│   │   ├── repositories/    # Async CRUD repositories (generic base + specific)
│   │   ├── services/        # Business logic (resume parsing, session management, export)
│   │   ├── ai_module/       # AI pipeline (LLM client, parsers, analyzer, optimizer, generators)
│   │   ├── billing_module/  # Stripe integration (checkout, webhook, portal)
│   │   ├── workers/         # ARQ async workers (AI task execution)
│   │   └── core/            # Config, security (JWT), database, cache (Redis), storage
│   └── migrations/          # Alembic migrations
│
└── frontend/
    ├── app/
    │   ├── (auth)/login/    # Login page with Google OAuth
    │   ├── (app)/           # Protected routes (dashboard, resume, job, optimize, results, billing)
    │   ├── api/auth/        # NextAuth route handler
    │   └── middleware.ts    # Route protection
    ├── components/
    │   ├── ui/              # Primitives (Button, Card, Badge, ProgressBar, MatchScore)
    │   ├── layout/          # Sidebar, BottomNav
    │   ├── resume/          # UploadZone, ResumeCard
    │   ├── result/          # ResultComparison, PremiumBlock
    │   └── shared/          # TaskPoller, etc.
    └── lib/
        ├── api.ts           # Typed API client with error handling
        └── hooks/           # useTaskStatus (TanStack Query polling)
```

---

## Development Steps

The project is organized into **7 sequential implementation steps**:

| Step | Focus | Status |
|------|-------|--------|
| **Step 1** | Authentication (Google OAuth, JWT, NextAuth, protected routes) | Not started |
| **Step 2** | Database models, Pydantic schemas, Alembic migrations | Not started |
| **Step 3** | Backend API endpoints, services, Redis session, rate limiting, mock AI worker | Not started |
| **Step 4** | Real AI module (LLM routing, multi-provider client, OCR, full pipeline) | Not started |
| **Step 5** | Stripe billing (checkout, webhooks, plan management, usage limits) | Not started |
| **Step 6** | Frontend foundation (design system, layout, shared components, dashboard) | Not started |
| **Step 7** | Wizard flow pages (upload → job → optimize → results), billing page | Not started |

---

## Key Specifications

### Authentication Flow
- NextAuth.js (Google Provider) → sends `id_token` to backend → backend verifies → issues JWT pair (access 15min, refresh 7d) → tokens stored in NextAuth JWT session (httpOnly cookie)

### Freemium vs Paid

| Feature | Free | Pro ($19/mo) |
|---------|------|--------------|
| AI Models | mistral-7b (OpenRouter) | GPT-4o-mini, GPT-4o, Claude Sonnet |
| Daily requests | 3 | Unlimited |
| Resume parsing | ✅ | ✅ |
| Gap analysis | Basic (keyword match) | Detailed (LLM) |
| Resume rewrite | ❌ (402) | ✅ |
| Cover letter | ❌ (402) | ✅ |
| Interview Q&A | ❌ (402) | ✅ |
| Export PDF/DOCX | ❌ (402) | ✅ |

### AI Model Routing

```
parse_resume   → openrouter/mistral-7b     (both plans)
extract_skills → openrouter/mistral-7b     (both plans)
analyze_job    → openrouter/mistral-7b (free) / openai/gpt-4o-mini (paid)
gap_analysis   → None (free) / openai/gpt-4o-mini (paid)
rewrite_resume → None (free) / anthropic/claude-sonnet-4-5 (paid)
cover_letter   → None (free) / anthropic/claude-sonnet-4-5 (paid)
interview_prep → None (free) / openai/gpt-4o (paid)
```

### HTTP Error Codes

| Code | Meaning |
|------|---------|
| 401 | Invalid/missing auth token |
| 402 | Upgrade required (feature restricted for free plan) |
| 403 | Insufficient permissions |
| 404 | Resource not found |
| 429 | Rate limit exceeded |
| 400 | Invalid request (e.g., unsupported file format) |

### Design Tokens

```
Colors:
  bg:      DEFAULT=#0f0f0f, surface=#1a1a1a, border=#2a2a2a, hover=#222222
  text:    primary=#f0f0f0, secondary=#888, muted=#555
  accent:  DEFAULT=#6366f1, hover=#4f46e5
  success: #22c55e, warning=#f59e0b, danger=#ef4444

Border radius: xl=12px, 2xl=16px, full=9999px
Font: Inter (system-ui fallback)
```

---

## Tech Stack Summary

| Layer | Technology |
|-------|-----------|
| Frontend framework | Next.js 14 (App Router) |
| Frontend styling | Tailwind CSS, shadcn/ui |
| Frontend state | TanStack Query, NextAuth.js |
| Backend framework | FastAPI (async) |
| ORM | SQLAlchemy 2.0 (async) |
| Database | PostgreSQL |
| Cache / Queue | Redis + ARQ |
| LLM Providers | OpenAI, Anthropic, OpenRouter |
| File storage | Supabase Storage |
| Billing | Stripe |
| Migrations | Alembic |
| File parsing | pdfplumber, python-docx, pytesseract (OCR) |
| PDF/DOCX export | reportlab, python-docx |

---

## Working Guidelines

When implementing this project:

1. **Follow steps sequentially** — each step builds on the previous one
2. **No mocks in production code** — mark mock implementations clearly during development
3. **Use async everywhere** — FastAPI + ARQ + async SQLAlchemy
4. **Pydantic v2** — use `ConfigDict(from_attributes=True)` not `orm_mode`
5. **UUID primary keys** — generate via `uuid.uuid4()`
6. **Clear separation** — mark mock vs real API explicitly
7. **Respect plan limitations** — return HTTP 402 with `{ upgrade_required: true, feature: "..." }` for restricted features
8. **Dark mode default** — all UI assumes dark theme
