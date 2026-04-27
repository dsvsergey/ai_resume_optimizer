# Step 3 — Backend API, Services та Redis Session

## Роль
Ти — Senior Backend Engineer. Реалізуєш API шар і сервіси для "AI Resume Optimizer".
FastAPI + async SQLAlchemy + Redis (aioredis).

## Передумова
- Step 1: автентифікація працює (JWT, get_current_user dependency)
- Step 2: всі моделі та репозиторії готові

---

## Завдання цього кроку

Реалізуй всі API endpoints, сервісний шар, Redis session та rate limiting.
**AI виклики — MOCK** (заглушки, реальний AI у Step 4).

---

## Структура (тільки новий код)

```
backend/app/
├── api/v1/
│   ├── resume.py      # POST /upload-resume, GET /resumes, GET /resumes/{id}
│   ├── job.py         # POST /jobs, GET /jobs/{id}
│   ├── optimize.py    # POST /optimize-resume
│   ├── tasks.py       # GET /tasks/{task_id}/status
│   └── export.py      # GET /results/{id}/export?format=pdf|docx
├── services/
│   ├── resume_service.py    # парсинг файлів (реальний: pdfplumber/docx)
│   ├── job_service.py       # обробка тексту вакансії
│   ├── session_service.py   # Redis wizard state
│   └── export_service.py    # генерація PDF/DOCX файлів
├── core/
│   ├── cache.py       # Redis client (aioredis)
│   ├── storage.py     # Supabase Storage upload/download
│   └── rate_limit.py  # Redis-based rate limiter
└── workers/
    └── ai_worker.py   # ARQ worker (MOCK AI pipeline)
```

---

## `core/cache.py`
```python
# aioredis async client
# get_redis() → AsyncGenerator[Redis, None]  (dependency)
# helpers:
#   await cache_set(key, value, ttl)
#   await cache_get(key) → str | None
#   await cache_delete(key)
```

## `core/rate_limit.py`
```python
# check_rate_limit(user_id: str, redis: Redis) → None
# Логіка:
#   key = f"rate:{user_id}:{today}"
#   count = await redis.incr(key)
#   if count == 1: await redis.expire(key, 86400)
#   if user.plan == FREE and count > 3:
#       raise HTTPException(429, "Daily limit reached. Upgrade to Pro.")
```

## `core/storage.py`
```python
# upload_file(file: UploadFile, path: str) → str  (повертає публічний URL)
# download_file(url: str) → bytes
# Реалізація: supabase-py клієнт або boto3 (конфіг через Settings)
# Fallback для розробки: зберігати у /tmp/uploads/
```

---

## `services/session_service.py`

Redis wizard state між кроками upload → job → optimize → export.

```python
SESSION_TTL = 86400  # 24 години

class WizardState(BaseModel):
    user_id: str
    step: Literal["upload", "job", "optimize", "export"]
    resume_id: str | None = None
    job_id: str | None = None
    result_id: str | None = None

async def create_session(user_id: str, redis: Redis) -> str:
    # генерувати session_id (UUID)
    # зберегти WizardState у Redis: key = "session:{session_id}"
    # повернути session_id

async def get_session(session_id: str, redis: Redis) -> WizardState | None:
    # отримати та десеріалізувати

async def update_session(session_id: str, data: dict, redis: Redis) -> None:
    # оновити окремі поля, зберегти назад

async def delete_session(session_id: str, redis: Redis) -> None:
    ...
```

---

## `services/resume_service.py`

```python
import hashlib, pdfplumber, docx

async def parse_resume_file(file: UploadFile) -> tuple[str, str]:
    """Повертає (plain_text, file_hash)"""
    content = await file.read()
    file_hash = hashlib.sha256(content).hexdigest()

    if file.content_type == "application/pdf":
        text = extract_pdf_text(content)
    elif file.content_type in ("application/vnd.openxmlformats...docx",):
        text = extract_docx_text(content)
    else:
        raise HTTPException(400, "Unsupported format. Use PDF or DOCX.")

    return text, file_hash

def extract_pdf_text(content: bytes) -> str:
    # pdfplumber → plain text
    # якщо текст порожній → повернути "[SCANNED_PDF]" (OCR у Step 4)

def extract_docx_text(content: bytes) -> str:
    # python-docx → plain text

async def get_or_create_parsed(
    text: str, file_hash: str,
    redis: Redis, resume_repo: ResumeRepository
) -> dict:
    # перевірити кеш Redis по file_hash
    # якщо є → повернути JSON
    # якщо ні → MOCK parsed_data (реальний AI у Step 4)
    # зберегти в кеш (TTL безстрокований для хешів)
```

---

## API Endpoints

### `api/v1/resume.py`

```python
# POST /upload-resume
#   auth: get_current_user
#   rate_limit: check_rate_limit
#   body: multipart/form-data (file: UploadFile) або { text: str }
#   flow:
#     1. upload file → Supabase Storage
#     2. parse_resume_file → (text, hash)
#     3. get_or_create_parsed → parsed_data (mock)
#     4. Resume.create в БД
#     5. create_session → session_id
#     6. повернути { resume_id, session_id, parsed_data }

# GET /resumes
#   auth: get_current_user
#   повернути список резюме користувача

# GET /resumes/{resume_id}
#   auth: get_current_user
#   перевірити ownership
```

### `api/v1/job.py`

```python
# POST /jobs
#   auth: get_current_user
#   body: JobCreate { company_name?, job_text }
#   flow:
#     1. хешувати job_text
#     2. Job.create в БД
#     3. update_session(step="job", job_id=...)
#     4. повернути JobOut

# GET /jobs/{job_id}
#   auth: get_current_user
```

### `api/v1/optimize.py`

```python
# POST /optimize-resume
#   auth: get_current_user
#   rate_limit: check_rate_limit
#   body: { resume_id: UUID, job_id: UUID, session_id: str }
#   flow:
#     1. перевірити ownership resume + job
#     2. check_rate_limit
#     3. перевірити дедуплікацію: result_repo.get_by_resume_and_job()
#        якщо є completed result → повернути одразу
#     4. Result.create(status="pending")
#     5. enqueue ARQ task: optimize_resume_task(result_id, user.plan)
#     6. update_session(step="optimize", result_id=...)
#     7. повернути { task_id, result_id }
```

### `api/v1/tasks.py`

```python
# GET /tasks/{task_id}/status
#   auth: get_current_user
#   flow:
#     1. result = result_repo.get_by_task_id(task_id)
#     2. якщо status == completed AND user.plan == FREE:
#        → повернути тільки preview_content, приховати full_content
#     3. повернути TaskStatusOut
```

### `api/v1/export.py`

```python
# GET /results/{result_id}/export?format=pdf|docx
#   auth: get_current_user
#   перевірити: user.plan == PAID (HTTP 402 якщо FREE)
#   повернути FileResponse з згенерованим файлом
#   (реальна генерація через reportlab/python-docx)
```

---

## `workers/ai_worker.py` — MOCK pipeline

```python
import asyncio
from arq import create_pool

async def optimize_resume_task(ctx, result_id: str, user_plan: str):
    """ARQ worker task — поки що MOCK, реальний AI у Step 4"""
    db = ctx['db']
    redis = ctx['redis']

    # оновити статус → processing
    await result_repo.update(result_id, {"status": "processing"})

    await asyncio.sleep(3)  # симуляція AI затримки

    # MOCK результат
    mock_result = {
        "match_score": 78,
        "missing_skills": ["Docker", "Kubernetes"],
        "improvements": [
            "Add quantified achievements",
            "Include relevant keywords from job description",
        ],
        "preview_content": "Your resume has been optimized for this position...",
        "full_content": "FULL OPTIMIZED RESUME CONTENT HERE...",
        "cover_letter": "Dear Hiring Manager..." if user_plan == "PAID" else None,
        "interview_qa": [{"q": "Tell me about yourself", "a": "..."}] if user_plan == "PAID" else None,
    }

    await result_repo.update(result_id, {
        "status": "completed",
        **mock_result
    })

class WorkerSettings:
    functions = [optimize_resume_task]
    redis_settings = RedisSettings.from_dsn(settings.REDIS_URL)
    ctx = {}  # додати db session у on_startup
```

---

## HTTP коди помилок (стандарт для всього проекту)

| Ситуація | HTTP код |
|---|---|
| Невалідний токен | 401 |
| Немає доступу до ресурсу | 403 |
| Ресурс не знайдено | 404 |
| Функція потребує paid план | 402 `{ "upgrade_required": true, "feature": "..." }` |
| Перевищено rate limit | 429 |
| Непідтримуваний формат файлу | 400 |

---

## Результат кроку
- [ ] 5 API роутерів з усіма endpoints
- [ ] Session service (Redis wizard state)
- [ ] Resume parsing (pdfplumber + python-docx)
- [ ] Rate limiting (Redis INCR)
- [ ] Storage service (Supabase або /tmp fallback)
- [ ] ARQ worker з MOCK AI pipeline
- [ ] Уніфіковані HTTP помилки

---

## Що НЕ реалізовувати на цьому кроці
- Реальні AI виклики — Step 4
- Stripe білінг — Step 5
- Frontend — Steps 6–7
