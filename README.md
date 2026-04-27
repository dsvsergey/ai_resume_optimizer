# AI Resume Optimizer

A full-stack SaaS application that helps job seekers tailor their resumes to specific job descriptions using AI. Upload a resume and a job description — get a gap analysis, an optimized resume, a cover letter, and interview Q&A. A built-in RAG assistant answers questions over your resume and the job context.

**Stack:** Next.js 14 App Router · FastAPI · PostgreSQL 16 · Redis 7 · ARQ · FAISS · Stripe

## Features

- **Google OAuth** sign-in via NextAuth, JWT-based backend sessions
- **Resume parsing** for PDF, DOCX, and plain text
- **Job analysis & gap detection** — matches resume skills against job requirements
- **AI resume rewrite** — tailored to the target role (Pro)
- **Cover letter generation** (Pro)
- **Interview Q&A generation** (Pro)
- **RAG assistant** — ask questions over your resume + job context (FAISS + OpenAI embeddings)
- **PDF / DOCX export** of the optimized resume (Pro)
- **Stripe billing** — Free tier and a $19/mo Pro tier with Checkout, Customer Portal, and webhooks
- **Async processing** — long-running AI tasks run in an ARQ worker; the frontend polls task status

## Deployment

### Prerequisites

- Docker & Docker Compose
- Python 3.11+ and [`uv`](https://github.com/astral-sh/uv)
- Node.js 18+ and npm
- API keys: OpenAI, Anthropic, OpenRouter, Google OAuth, Stripe

### 1. Clone and configure environment

```bash
git clone <repo-url> ai_resume_optimizer
cd ai_resume_optimizer

# Backend
cp backend/.env.example backend/.env
# Edit backend/.env and fill in DATABASE_URL, REDIS_URL, SECRET_KEY,
# GOOGLE_CLIENT_ID/SECRET, OPENAI_API_KEY, ANTHROPIC_API_KEY,
# OPENROUTER_API_KEY, STRIPE_*, FAISS_INDEX_DIR

# Frontend
cp frontend/.env.example frontend/.env.local
# Edit frontend/.env.local and fill in NEXTAUTH_SECRET, NEXTAUTH_URL,
# GOOGLE_CLIENT_ID/SECRET, NEXT_PUBLIC_BACKEND_URL,
# NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY
```

### 2. Start infrastructure (PostgreSQL + Redis)

```bash
docker-compose up -d
```

### 3. Backend — install, migrate, run

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. ARQ worker (separate terminal)

```bash
cd backend
uv run arq app.workers.ai_worker.WorkerSettings
```

### 5. Frontend — install and run

```bash
cd frontend
npm install
npm run dev
```

The app will be available at:

- Frontend — http://localhost:3000
- Backend API — http://localhost:8000
- API docs (Swagger) — http://localhost:8000/docs

### Stripe webhooks (local development)

Forward Stripe events to the local backend with the Stripe CLI:

```bash
stripe listen --forward-to localhost:8000/api/v1/billing/webhook
```

Copy the printed `whsec_…` secret into `STRIPE_WEBHOOK_SECRET` in `backend/.env`.

### Production build

```bash
# Backend
cd backend
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000

# Frontend
cd frontend
npm run build
npm start
```
