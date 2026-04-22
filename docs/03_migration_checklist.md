# Чеклист міграції до Pragmatic Layered Architecture

## Ітерація 1 — Domain Ports (Інтерфейси)

- [ ] Створити `domain/ports/repositories.py`
  - [ ] `IResumeRepository` (Protocol)
  - [ ] `IJobRepository` (Protocol)
  - [ ] `IResultRepository` (Protocol)
  - [ ] `IUserRepository` (Protocol)
  - [ ] `ISubscriptionRepository` (Protocol)
- [ ] Створити `domain/ports/llm.py`
  - [ ] `ILLMClient` (Protocol)
  - [ ] `ILLMRouter` (Protocol)
- [ ] Створити `domain/ports/storage.py`
  - [ ] `IStorageService` (Protocol)
- [ ] Створити `domain/ports/cache.py`
  - [ ] `ICacheService` (Protocol)
- [ ] Написати тест: `isinstance(RedisCache(), ICacheService) == True`

---

## Ітерація 2 — Domain Entities

- [ ] Створити `domain/entities/user.py` — `UserEntity` dataclass
- [ ] Створити `domain/entities/resume.py` — `ResumeEntity` dataclass
- [ ] Створити `domain/entities/job.py` — `JobEntity` dataclass
- [ ] Створити `domain/entities/result.py`
  - [ ] `ResultEntity` dataclass
  - [ ] `ResultStatus` Enum
  - [ ] `.to_preview()` метод
  - [ ] `.is_accessible_for_plan()` метод
- [ ] Перевірити: жодного `import sqlalchemy` у `domain/`

---

## Ітерація 3 — Use Cases

- [ ] Створити `application/use_cases/upload_resume.py`
  - [ ] `UploadResumeInput` dataclass
  - [ ] `UploadResumeOutput` dataclass
  - [ ] `UploadResumeUseCase.execute()`
  - [ ] Перевірка: зберігає файл, повертає `resume_id` + `session_id`
- [ ] Створити `application/use_cases/create_job.py`
  - [ ] `CreateJobUseCase.execute()`
- [ ] Створити `application/use_cases/optimize_resume.py`
  - [ ] `OptimizeResumeInput` / `OptimizeResumeOutput`
  - [ ] `OptimizeResumeUseCase.execute()`
  - [ ] Перевірка ownership
  - [ ] Дедуплікація completed results
  - [ ] Enqueue task
- [ ] Створити `application/use_cases/get_result.py`
  - [ ] `GetResultUseCase.execute()`
  - [ ] FREE plan → `.to_preview()`
  - [ ] PAID plan → повний результат
- [ ] Створити `application/use_cases/upgrade_plan.py`
  - [ ] `UpgradePlanUseCase.execute()` — Stripe Checkout + Portal
- [ ] Перевірити: жодного `import fastapi` у `application/`

---

## Ітерація 4 — Рефакторинг роутерів

- [ ] `api/v1/optimize.py` → делегувати до `OptimizeResumeUseCase`
  - [ ] Прибрати прямі виклики репозиторіїв
  - [ ] Прибрати ARQ enqueue з роутера
  - [ ] Залишити: HTTP parsing + response mapping
- [ ] `api/v1/tasks.py` → делегувати до `GetResultUseCase`
- [ ] `api/v1/resume.py` → делегувати до `UploadResumeUseCase`
- [ ] `api/v1/job.py` → делегувати до `CreateJobUseCase`
- [ ] `api/v1/billing.py` → делегувати до `UpgradePlanUseCase`
- [ ] Перевірити: кожен роутер ≤ 20 рядків logic

---

## Ітерація 5 — Dependency Injection

- [ ] Створити `api/dependencies.py`
  - [ ] `get_upload_resume_use_case()`
  - [ ] `get_create_job_use_case()`
  - [ ] `get_optimize_resume_use_case()`
  - [ ] `get_result_use_case()`
  - [ ] `get_upgrade_plan_use_case()`
- [ ] Підключити до роутерів через `Depends()`
- [ ] Перевірити: Use Cases отримують mock у тестах через `app.dependency_overrides`

---

## Ітерація 6 — Infrastructure Adapters

- [ ] Перенести `repositories/` → `infrastructure/db/repositories/`
  - [ ] `SQLAlchemyResumeRepo` реалізує `IResumeRepository`
  - [ ] `SQLAlchemyJobRepo` реалізує `IJobRepository`
  - [ ] `SQLAlchemyResultRepo` реалізує `IResultRepository`
- [ ] Створити `infrastructure/ai/llm_client.py`
  - [ ] `LLMClientAdapter` реалізує `ILLMClient`
  - [ ] Перенести логіку з `ai_module/client.py`
- [ ] Створити `infrastructure/cache/redis_cache.py`
  - [ ] `RedisCacheService` реалізує `ICacheService`
- [ ] Створити `infrastructure/storage/supabase_storage.py`
  - [ ] `SupabaseStorageService` реалізує `IStorageService`
- [ ] Оновити `workers/ai_worker.py`
  - [ ] Прибрати прямі виклики репозиторіїв
  - [ ] Делегувати до `AIOptimizationPipeline`

---

## Ітерація 7 — Тести

- [ ] `tests/use_cases/test_upload_resume.py`
  - [ ] test: новий файл зберігається
  - [ ] test: дублікат по хешу повертає існуючий resume_id
  - [ ] test: непідтримуваний формат → ValueError
- [ ] `tests/use_cases/test_optimize_resume.py`
  - [ ] test: створює pending result та ставить у чергу
  - [ ] test: дедуплікація — не створює новий result
  - [ ] test: чужий resume → PermissionError
- [ ] `tests/use_cases/test_get_result.py`
  - [ ] test: FREE план → full_content=None
  - [ ] test: PAID план → full_content присутній
  - [ ] test: чужий result → PermissionError
- [ ] `tests/domain/test_result_entity.py`
  - [ ] test: `.to_preview()` обнуляє платний контент
  - [ ] test: `.is_accessible_for_plan("FREE")` → True/False

---

## Фінальна перевірка

- [ ] `domain/` — нуль залежностей від FastAPI / SQLAlchemy / Redis / Stripe
- [ ] `application/` — нуль залежностей від FastAPI / конкретних DB / LLM провайдерів
- [ ] `infrastructure/` — реалізує всі Protocols з `domain/ports/`
- [ ] `api/v1/` — кожен роутер ≤ 30 рядків (parsing + use case call + response)
- [ ] Всі Use Cases покриті unit тестами (без реального DB)
- [ ] `isinstance()` перевірки для всіх Port реалізацій
