# Аналіз архітектури: AI Resume Optimizer

## 1. Поточна структура проекту

```
backend/app/
├── core/           config, security, database, cache, storage, rate_limit
├── models/         SQLAlchemy ORM моделі
├── schemas/        Pydantic схеми
├── repositories/   async CRUD через SQLAlchemy
├── services/       resume_service, job_service, session_service, export_service
├── api/v1/         FastAPI роутери (auth, resume, job, optimize, tasks, export, billing)
├── ai_module/      router, client, parsers, analyzer, optimizer, generators
├── agents/         BaseAgent, AnalyzerAgent, WriterAgent, ReviewerAgent, Orchestrator
├── rag/            embeddings, indexer, retriever, qa
├── billing_module/ plans, stripe, webhook, usage
└── workers/        ai_worker (ARQ)
```

---

## 2. Що вже є з Clean Architecture

### ✅ Присутнє

| Принцип | Де реалізовано |
|---|---|
| Розділення відповідальностей | `models/` ≠ `schemas/` ≠ `api/` |
| Repository Pattern | `repositories/` абстрагує доступ до БД |
| Dependency Injection | FastAPI `Depends()` для DB, Redis, auth |
| DTO / Schema separation | Pydantic схеми відокремлені від ORM |
| Domain-specific modules | `ai_module/`, `billing_module/`, `rag/` |

### ❌ Відсутнє / Порушено

| Проблема | Конкретний приклад |
|---|---|
| **Немає Domain Layer** | Бізнес-логіка розпорошена між `services/`, `workers/`, `api/` |
| **Use Cases не виділені** | `api/v1/optimize.py` містить і HTTP логіку, і оркестрацію |
| **Залежності йдуть у неправильний бік** | `services/resume_service.py` безпосередньо імпортує репозиторії |
| **Немає Application Layer** | Відсутній шар між API та domain логікою |
| **Infrastructure просочується в domain** | `ai_module/client.py` знає про конкретні API провайдери — цей detail витікає вгору |
| **Workers знають про БД напряму** | `ai_worker.py` має прямий доступ до `result_repo`, `resume_repo` |
| **Відсутні інтерфейси (Ports)** | Немає абстракцій для LLM, Storage, Cache — прив'язка до конкретних реалізацій |

---

## 3. Де саме болить зараз

### 3.1 `api/v1/optimize.py` — змішує шари
```python
# ЗАРАЗ: роутер знає про дедуплікацію, ARQ, репозиторії
@router.post("/optimize-resume")
async def optimize_resume(body, user, db, redis):
    # перевірка ownership         ← domain logic
    # дедуплікація результатів    ← domain logic  
    # Result.create(status=...)   ← repository call
    # enqueue ARQ task            ← infrastructure
    # update_session(...)         ← infrastructure
    return {...}
```

Один роутер робить 5 різних речей з 3 різних шарів.

### 3.2 `workers/ai_worker.py` — god function
```python
async def optimize_resume_task(ctx, result_id, user_plan):
    # завантажує дані з БД       ← repository
    # оновлює статус             ← repository  
    # викликає AI агентів        ← domain
    # зберігає результат         ← repository
    # кешує в Redis              ← infrastructure
```

### 3.3 Відсутність інтерфейсів
```python
# ЗАРАЗ: пряма залежність від конкретного класу
from app.repositories.resume_repo import ResumeRepository

# ТРЕБА: залежність від абстракції
from app.domain.ports import IResumeRepository
```

---

## 4. Оцінка доцільності повної Clean Architecture

### Проект: FastAPI + async + AI pipeline + ARQ workers

| Фактор | Оцінка |
|---|---|
| Розмір проекту | Середній (7 кроків, ~15 модулів) |
| Складність domain логіки | Висока (AI pipeline, billing, RAG, agents) |
| Кількість зовнішніх залежностей | Висока (OpenAI, Anthropic, Stripe, Redis, Supabase, FAISS) |
| Потреба в тестуванні | Висока (AI логіка потребує unit тестів з моками) |
| Потенціал зміни провайдерів | Середній (LLM провайдери змінюються, Stripe → інший) |

### Висновок

**Повна класична Clean Architecture (Uncle Bob) — надлишкова.** Чотири концентричні кола з чіткими правилами залежностей для Python/FastAPI проекту такого масштабу додадуть ~40% коду без пропорційної вигоди.

**Оптимальний підхід: Pragmatic Layered Architecture** — виділити Application Layer (Use Cases) та Ports/Adapters для зовнішніх залежностей, зберігши поточну зрозумілу структуру.

---

## 5. Що саме потрібно додати

### Рівень пріоритету

**Критично (одразу):**
1. Виділити `use_cases/` — прибрати бізнес-логіку з роутерів
2. Додати `domain/ports.py` — інтерфейси для LLM, Storage, Cache
3. Інвертувати залежності в `ai_module/` та `workers/`

**Важливо (при рефакторингу):**
4. Відокремити domain entities від ORM моделей
5. Виділити `domain/services/` для чистої бізнес-логіки

**Бажано (при зростанні):**
6. Event-driven між Use Cases та Workers
7. CQRS для read/write операцій з Results

Детальний план модернізації — у файлі `02_modernization_plan.md`.
