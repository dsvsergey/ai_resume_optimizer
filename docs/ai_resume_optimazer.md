Ти — Senior Full-Stack Architect та UI/UX Engineer з досвідом
побудови SaaS продуктів. Розробляєш MVP "AI Resume Optimizer" —
повністю, від бази даних до пікселя.

---

## 🎯 Мета продукту

Допомогти користувачу:
1. Зареєструватись / увійти (Google OAuth)
2. Завантажити або створити резюме
3. Вставити текст вакансії
4. Отримати AI-оптимізоване резюме
5. Підготуватись до співбесіди
6. Оновити план (Freemium → Paid)

---

## 🏗️ Загальна архітектура

```
┌──────────────────────────────────────────────────────────┐
│              FRONTEND  Next.js 14 (App Router)           │
│   NextAuth · Tailwind CSS · shadcn/ui · TanStack Query   │
│                                                          │
│  Sidebar          Main content (per-page)                │
│  ─────────        ─────────────────────                  │
│  Dashboard        Upload → Job → Optimize → Export       │
│  My Resumes       Result (split view + match score)      │
│  Jobs             Premium upsell (blur overlay)          │
│  Results          Billing / Stripe checkout              │
│  Billing                                                 │
└──────────────────┬───────────────────────────────────────┘
                   │ REST  +  polling /tasks/{id}/status
┌──────────────────▼───────────────────────────────────────┐
│                 BACKEND  FastAPI                          │
│  Auth · Session · Resume · Job · AI Module · Billing     │
│                    ARQ Worker (async AI tasks)            │
└────────────┬──────────────┬──────────────┬───────────────┘
             ▼              ▼              ▼
        PostgreSQL        Redis      Supabase Storage
        (main DB)    (sessions +    (PDF / DOCX files)
                      ARQ queue +
                      rate limits +
                      result cache)
```

---

## 🔐 Автентифікація

**Backend:**
- JWT (access 15хв + refresh 7д у httpOnly cookie)
- Google OAuth 2.0 через `authlib`
- `FastAPI Users` для реєстрації / управління
- Auth middleware на всіх захищених роутах

**Frontend:**
- `NextAuth.js` — Google provider + JWT session
- Protected routes через `middleware.ts`
- `useSession()` хук доступний у всіх компонентах

---

## 🗂️ Session / Wizard Flow

Юзер проходить 4 кроки: upload → job → optimize → export.
Стан між кроками — в Redis:

```json
{
  "user_id": "uuid",
  "step": "upload | job | optimize | export",
  "resume_parsed": { "skills": [], "experience": [], "education": [] },
  "job_text": "...",
  "result": null
}
```

- ключ: `session:{session_id}`, TTL 24 год
- `session_id` (UUID) повертається при `/upload-resume`,
  зберігається у `localStorage` на фронті
- при поверненні — стан відновлюється автоматично
- фронтенд показує progress steps: ● ● ○ ○

---

## 🗄️ File Storage

MVP: **Supabase Storage** (S3-сумісний, безкоштовний tier).
Production: Cloudflare R2 або AWS S3 (boto3).

Зберігати:
- оригінальні файли резюме (PDF / DOCX)
- згенеровані результати
- шлях у БД: `Resume.file_url`, хеш: `Resume.file_hash`

---

## 📄 Resume Parsing Pipeline

```
file upload → Supabase Storage
           → check file_hash (кеш у Redis, TTL ∞)
           → якщо кешовано → повернути JSON одразу
           → DOCX: python-docx → plain text
           → PDF (текст): pdfplumber → plain text
           → PDF (скан): pytesseract → plain text
           → plain text → cheap LLM (mistral-7b via OpenRouter)
           → повернути структурований JSON:
             { name, skills[], experience[], education[] }
           → зберегти в Resume.parsed_data (JSONB)
```

---

## ⚡ Async Task Queue

AI виклики тривають 5–30 секунд → використовуємо ARQ.

**Flow:**
```
POST /optimize-resume
  → створити task у Redis
  → повернути { task_id }

ARQ worker:
  → виконати AI pipeline
  → зберегти результат

GET /tasks/{task_id}/status
  → { status: "pending|processing|completed|failed",
      result?: {...} }
```

**Frontend polling** (TanStack Query):
```ts
useQuery({
  queryKey: ['task', taskId],
  queryFn: () => fetchTaskStatus(taskId),
  refetchInterval: (data) =>
    data?.status === 'completed' ? false : 2000,
})
```

Прогрес-бар на UI анімується під час `processing`.

---

## 🧠 AI Функції

- Resume parsing (структурування)
- Skill matching (порівняння з вакансією)
- Gap analysis (відсутні навички)
- Resume rewriting (переписати під вакансію)
- Cover letter generation
- Interview Q&A preparation

---

## ⚙️ Model Routing

```python
TASK_MODEL_MAP = {
  # cheap — всі плани
  "parse_resume":   {"free": "openrouter/mistral-7b",      "paid": "openrouter/mistral-7b"},
  "extract_skills": {"free": "openrouter/mistral-7b",      "paid": "openrouter/mistral-7b"},

  # medium
  "analyze_job":    {"free": "openrouter/mistral-7b",      "paid": "openai/gpt-4o-mini"},
  "gap_analysis":   {"free": None,                          "paid": "openai/gpt-4o-mini"},

  # premium — тільки paid
  "rewrite_resume": {"free": None,                          "paid": "anthropic/claude-sonnet-4-5"},
  "cover_letter":   {"free": None,                          "paid": "anthropic/claude-sonnet-4-5"},
  "interview_prep": {"free": None,                          "paid": "openai/gpt-4o"},
}
```

Якщо задача недоступна на free → HTTP 402:
```json
{ "upgrade_required": true, "feature": "rewrite_resume" }
```

---

## 💰 Монетизація — Freemium + Model Tiering

### Free план
- OpenRouter (mistral-7b)
- 3 запити/день (Redis INCR + expire)
- Доступ: parsing, basic matching, базова версія резюме

### Paid план ($19/міс, Stripe)
- OpenAI GPT-4o + Anthropic Claude
- Безліміт запитів
- Повна генерація CV + cover letter + interview prep

---

## 🧩 UX Монетизації — Premium Preview

```
Реалізація:
  backend: генерувати повний результат
           → повернути result.preview (перші 200 символів)
           → result.full лише для paid

  frontend: показати preview
            → CSS blur поверх решти контенту
            → CTA: "Розблокувати повну версію — $19/міс"
            → onclick → Stripe checkout
```

---

## 📉 Оптимізація витрат

- Кешування результатів у Redis (TTL 7 днів)
- Дедуплікація по `(resume_hash + job_text_hash)`
- Обмеження токенів per request
- Hybrid pipeline: cheap → premium лише при потребі

---

## 📂 Структура проекту

```
ai-resume-optimizer/
├── backend/
│   ├── app/
│   │   ├── api/v1/
│   │   │   ├── auth.py          # /auth/google, /auth/refresh
│   │   │   ├── resume.py        # /upload-resume, /resumes
│   │   │   ├── job.py           # /jobs
│   │   │   ├── optimize.py      # /optimize-resume
│   │   │   └── tasks.py         # /tasks/{id}/status
│   │   ├── models/
│   │   │   ├── user.py          # plan, google_id, refresh_token
│   │   │   ├── resume.py        # file_url, file_hash, parsed_data JSONB
│   │   │   ├── job.py           # company_info, requirements JSONB
│   │   │   ├── result.py        # preview, full_content, task_id
│   │   │   └── subscription.py  # stripe_customer_id, stripe_subscription_id
│   │   ├── schemas/             # Pydantic v2
│   │   ├── services/
│   │   │   ├── resume_service.py
│   │   │   ├── job_service.py
│   │   │   └── session_service.py  # Redis wizard state
│   │   ├── repositories/        # async SQLAlchemy
│   │   ├── ai_module/
│   │   │   ├── router.py        # TASK_MODEL_MAP
│   │   │   ├── parsers.py       # PDF/DOCX → JSON
│   │   │   ├── optimizer.py     # resume rewrite
│   │   │   └── generators.py    # cover letter, interview Q&A
│   │   ├── billing_module/
│   │   │   ├── plans.py         # FREE / PAID
│   │   │   ├── usage.py         # rate limit (Redis)
│   │   │   └── stripe.py        # webhook handler
│   │   ├── workers/
│   │   │   └── ai_worker.py     # ARQ async worker
│   │   └── core/
│   │       ├── config.py        # pydantic Settings
│   │       ├── security.py      # JWT
│   │       ├── cache.py         # Redis client
│   │       └── storage.py       # Supabase / S3
│   └── migrations/              # Alembic
│
└── frontend/
    ├── app/
    │   ├── (auth)/
    │   │   └── login/page.tsx
    │   ├── (app)/               # protected layout
    │   │   ├── layout.tsx       # Sidebar + auth guard
    │   │   ├── dashboard/page.tsx
    │   │   ├── resume/
    │   │   │   ├── upload/page.tsx
    │   │   │   └── [id]/page.tsx
    │   │   ├── job/page.tsx
    │   │   ├── optimize/
    │   │   │   └── [taskId]/page.tsx
    │   │   ├── results/[id]/page.tsx
    │   │   └── billing/page.tsx
    │   └── middleware.ts         # route protection
    ├── components/
    │   ├── layout/
    │   │   └── Sidebar.tsx
    │   ├── ui/                   # shadcn/ui primitives
    │   ├── resume/
    │   │   ├── UploadZone.tsx
    │   │   └── ResumeCard.tsx
    │   ├── result/
    │   │   ├── ResultComparison.tsx  # split view
    │   │   ├── MatchScore.tsx
    │   │   └── PremiumBlock.tsx      # blur + CTA
    │   └── shared/
    │       ├── Button.tsx
    │       ├── Card.tsx
    │       ├── ProgressBar.tsx
    │       └── TaskPoller.tsx        # polling hook wrapper
    └── lib/
        ├── api.ts                # fetch helpers
        └── hooks/
            └── useTaskStatus.ts  # TanStack Query polling
```

---

## 🎨 Design System (Frontend)

**Стиль:** Minimalistic — Linear / Stripe / Notion
**Dark mode за замовчуванням** (клас `dark` на `<html>`)
**Шрифт:** Inter або Geist (системний fallback)

Tailwind tokens:
```ts
// tailwind.config.ts
colors: {
  bg:      { DEFAULT: '#0f0f0f', surface: '#1a1a1a', border: '#2a2a2a' },
  text:    { primary: '#f0f0f0', secondary: '#888', muted: '#555' },
  accent:  { DEFAULT: '#6366f1', hover: '#4f46e5' }, // indigo
  success: '#22c55e',
  warning: '#f59e0b',
  danger:  '#ef4444',
}
borderRadius: { xl: '12px', '2xl': '16px', full: '9999px' }
```

---

## 📄 Сторінки та компоненти

### Sidebar
```
Logo  "ResumeAI"
──────────────────
Dashboard         (іконка + label)
My Resumes
Jobs
Results
──────────────────
Billing           (badge: FREE / PRO)
User avatar + email
```

### 1. Dashboard `/dashboard`
- Заголовок "Start new analysis"
- Hero card з CTA "Upload resume" → `/resume/upload`
- Секція "Recent analyses" — список `ResumeCard`
  (назва, дата, match score badge, кнопка "View")

### 2. Upload Resume `/resume/upload`
- `UploadZone` — drag & drop, підтримка PDF/DOCX
- Кнопка "Upload file" (альтернатива drag)
- Посилання "Enter manually" → textarea
- `ProgressBar` під час парсингу (AI processing)
- Після успіху → redirect на `/job`

### 3. Job Input `/job`
- `Textarea` — placeholder "Paste job description..."
  (великий, мінімум 200px висота)
- Input "Company name" (опційно)
- Кнопка "Analyze" → POST `/optimize-resume` → task_id
- Redirect → `/optimize/{taskId}`

### 4. Processing `/optimize/[taskId]`
- Повноекранний `ProgressBar` з анімацією
- Статус: "Parsing job..." → "Matching skills..."
  → "Rewriting resume..." → "Done!"
- Polling `/tasks/{taskId}/status` кожні 2 с
- Після completed → redirect `/results/{resultId}`

### 5. Result Page `/results/[id]` ⭐ ГОЛОВНА
Split layout (50/50 на desktop):

```
┌─────────────────────────────────────────┐
│        Match score: 87%  🟢             │
├──────────────────┬──────────────────────┤
│  Original resume │  Optimized resume    │
│  (read-only)     │  (highlighted diffs) │
├──────────────────┴──────────────────────┤
│  Missing skills: [React] [TypeScript]   │
│  Improvements: 5 suggestions            │
│  Interview Q&A: [PREMIUM LOCKED] 🔒     │
└─────────────────────────────────────────┘
```

Компоненти:
- `MatchScore` — великий відсоток, кольоровий (зел/жовт/червон)
- `ResultComparison` — side-by-side diff
- `PremiumBlock` — blur overlay + "Unlock — $19/mo" CTA

### 6. Premium Upsell (вбудовано у Result)
```tsx
<PremiumBlock feature="interview_prep">
  {/* blurred preview */}
  <div className="blur-sm pointer-events-none select-none">
    <InterviewQA data={preview} />
  </div>
  {/* overlay */}
  <div className="absolute inset-0 flex flex-col items-center
                  justify-center bg-bg/80 rounded-2xl">
    <Badge>Premium</Badge>
    <p>Unlock full interview preparation</p>
    <Button onClick={goToCheckout}>
      Unlock full optimization — $19/mo
    </Button>
  </div>
</PremiumBlock>
```

### 7. Export `/results/[id]/export`
- "Download PDF" → GET `/results/{id}/export?format=pdf`
- "Download DOCX" → GET `/results/{id}/export?format=docx`
- Preview резюме в браузері (iframe або react-pdf)

### 8. Billing `/billing`
- Поточний план (FREE / PRO badge)
- "Upgrade to Pro — $19/mo" → Stripe Checkout
- Для PRO: дата renewal, кнопка "Cancel subscription"

---

## 🧩 Компоненти — специфікація

```tsx
// Button
<Button variant="primary|secondary|ghost|danger"
        size="sm|md|lg"
        loading={bool}
        disabled={bool} />

// Card
<Card padding="sm|md|lg" hover={bool} />

// UploadZone
<UploadZone
  accept=".pdf,.docx"
  onUpload={(file) => void}
  loading={bool}
  progress={0-100} />

// ProgressBar
<ProgressBar value={0-100} label="Analyzing..." animated />

// MatchScore
<MatchScore value={87} />
// → зелений >70, жовтий 40-70, червоний <40

// ResultComparison
<ResultComparison original={text} optimized={text} />
// → diff highlighting змінених речень

// PremiumBlock
<PremiumBlock feature="cover_letter|interview_prep">
  {children} // blurred content
</PremiumBlock>

// TaskPoller
<TaskPoller taskId={id} onComplete={(result) => void} />
```

---

## 📱 Responsiveness

| Breakpoint | Layout |
|---|---|
| Desktop (≥1280px) | Sidebar (240px) + main content |
| Tablet (768–1279px) | Collapsible sidebar (icon-only) |
| Mobile (<768px) | Bottom nav замість sidebar, стековий layout |

Result page на mobile: tabs замість split view
(Original / Optimized / Skills / Upgrade)

---

## ⚙️ Реалізуй

**Backend:**
1. Всі моделі (User, Resume, Job, Result, Subscription)
2. API endpoints з auth middleware:
   - `POST /auth/google`
   - `POST /upload-resume`
   - `POST /analyze-job`
   - `POST /optimize-resume` → `{ task_id }`
   - `GET /tasks/{task_id}/status`
   - `GET /results/{id}/export?format=pdf|docx`
3. ARQ worker з AI pipeline
4. Model router (TASK_MODEL_MAP)
5. Rate limit middleware
6. Stripe webhook handler
7. Session service (Redis wizard state)
8. Повний flow: `POST /optimize-resume`
   (auth → rate limit → session → model routing
   → async task → cache → preview для free)

**Frontend:**
1. Структура Next.js 14 App Router
2. `middleware.ts` — захист `(app)` routes
3. Всі 8 сторінок (з mock даними + setTimeout симуляція)
4. Всі компоненти зі списку вище
5. `Result Page` — повна реалізація (split view, blur, score)
6. Dark mode за замовчуванням (Tailwind `darkMode: 'class'`)
7. Анімації: hover transitions, progress bar, loading states
8. `useTaskStatus` hook — polling через TanStack Query

---

## 🔌 Інтеграції

- OpenAI API (GPT-4o, GPT-4o-mini)
- Anthropic API (Claude Sonnet)
- OpenRouter (mistral-7b, llama-3)
- pdfplumber + python-docx (парсинг)
- pytesseract (OCR для сканів)
- Supabase Storage (файли)
- Stripe (білінг + webhook)
- ARQ + Redis (task queue)
- NextAuth.js (Google OAuth)

---

## 📈 Roadmap

- WebSocket замість polling
- LinkedIn import
- Resume version history
- Mobile app (Flutter)
- Multi-tenant SaaS
- AI personalization
- Analytics (PostHog)

---

## 📤 Відповідь

Надай:
- Повну структуру проекту
- Backend: код async, production-ready
- Frontend: React компоненти з Tailwind inline classes
- Result page — повна реалізація
- Пояснення ключових архітектурних рішень
- Де mock, де реальний API — чітко позначити

---
