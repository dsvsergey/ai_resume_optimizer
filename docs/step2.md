# Step 2 — Моделі бази даних та міграції

## Роль
Ти — Senior Backend Engineer. Розробляєш шар даних для "AI Resume Optimizer".
ORM: **async SQLAlchemy 2.0**, БД: **PostgreSQL**, міграції: **Alembic**.

## Передумова
Step 1 виконано: є `core/database.py`, `core/config.py`, модель `User`.

---

## Завдання цього кроку

Реалізуй всі ORM-моделі, Pydantic-схеми та Alembic-міграції.

---

## Моделі — детальна специфікація

### `models/resume.py`
```python
class Resume(Base):
    id: UUID (PK)
    user_id: UUID (FK → users.id, ondelete CASCADE)
    title: str                    # ім'я файлу або "Manual entry"
    file_url: str | None          # Supabase Storage URL
    file_hash: str | None         # SHA-256 для кешування парсингу
    original_text: Text | None    # plain text після парсингу
    parsed_data: JSONB | None     # { name, skills[], experience[], education[] }
    created_at: datetime
    updated_at: datetime
```

### `models/job.py`
```python
class Job(Base):
    id: UUID (PK)
    user_id: UUID (FK → users.id, ondelete CASCADE)
    company_name: str | None
    job_text: Text                # повний текст вакансії
    job_text_hash: str            # SHA-256 для кешування
    requirements: JSONB | None    # { skills[], experience_level, keywords[] }
    created_at: datetime
```

### `models/result.py`
```python
class Result(Base):
    id: UUID (PK)
    user_id: UUID (FK → users.id)
    resume_id: UUID (FK → resumes.id)
    job_id: UUID (FK → jobs.id)
    task_id: str | None           # ARQ task ID
    status: Enum('pending', 'processing', 'completed', 'failed')
    match_score: int | None       # 0–100
    missing_skills: JSONB | None  # ["React", "TypeScript"]
    improvements: JSONB | None    # список покращень
    preview_content: Text | None  # перші 200 символів (для free)
    full_content: Text | None     # повний результат (тільки paid)
    cover_letter: Text | None     # тільки paid
    interview_qa: JSONB | None    # тільки paid
    error_message: str | None
    created_at: datetime
    updated_at: datetime
```

### `models/subscription.py`
```python
class Subscription(Base):
    id: UUID (PK)
    user_id: UUID (FK → users.id, unique)
    stripe_customer_id: str | None
    stripe_subscription_id: str | None
    status: Enum('active', 'canceled', 'past_due', 'trialing')
    current_period_end: datetime | None
    created_at: datetime
    updated_at: datetime
```

---

## Pydantic схеми (schemas/)

### `schemas/resume.py`
```python
class ResumeCreate(BaseModel):
    title: str

class ResumeOut(BaseModel):
    id: UUID
    title: str
    file_url: str | None
    parsed_data: dict | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class ParsedResumeData(BaseModel):
    name: str | None
    skills: list[str]
    experience: list[dict]   # { title, company, duration, description }
    education: list[dict]    # { degree, institution, year }
```

### `schemas/job.py`
```python
class JobCreate(BaseModel):
    company_name: str | None = None
    job_text: str = Field(min_length=50)

class JobOut(BaseModel):
    id: UUID
    company_name: str | None
    requirements: dict | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)
```

### `schemas/result.py`
```python
class ResultOut(BaseModel):
    id: UUID
    status: str
    match_score: int | None
    missing_skills: list[str] | None
    improvements: list[str] | None
    preview_content: str | None
    full_content: str | None        # None якщо free план
    cover_letter: str | None        # None якщо free план
    interview_qa: list[dict] | None # None якщо free план
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class TaskStatusOut(BaseModel):
    task_id: str
    status: str   # pending | processing | completed | failed
    result_id: UUID | None = None
    error: str | None = None
```

### `schemas/subscription.py`
```python
class SubscriptionOut(BaseModel):
    status: str
    current_period_end: datetime | None
    model_config = ConfigDict(from_attributes=True)
```

---

## Repositories (async SQLAlchemy)

### `repositories/base.py`
```python
# Generic async CRUD:
# get(id) → Model | None
# get_by(field, value) → Model | None
# create(schema) → Model
# update(id, data) → Model
# delete(id) → bool
# list(user_id, limit, offset) → list[Model]
```

### `repositories/resume_repo.py`
```python
# get_by_hash(file_hash) → Resume | None  (для кешу)
# list_by_user(user_id) → list[Resume]
```

### `repositories/result_repo.py`
```python
# get_by_task_id(task_id) → Result | None
# get_by_resume_and_job(resume_id, job_id) → Result | None  (дедуплікація)
```

---

## Alembic міграції

Створи міграцію `001_initial_schema.py`:
- Таблиці: `users`, `resumes`, `jobs`, `results`, `subscriptions`
- Усі FK constraints з `ondelete` правилами
- Індекси:
  ```sql
  CREATE INDEX idx_resumes_user_id ON resumes(user_id);
  CREATE INDEX idx_resumes_file_hash ON resumes(file_hash);
  CREATE INDEX idx_jobs_user_id ON jobs(user_id);
  CREATE INDEX idx_jobs_text_hash ON jobs(job_text_hash);
  CREATE INDEX idx_results_user_id ON results(user_id);
  CREATE INDEX idx_results_task_id ON results(task_id);
  CREATE INDEX idx_results_resume_job ON results(resume_id, job_id);
  ```

---

## Важливі деталі реалізації

1. Всі `id` — `UUID`, генерувати через `uuid.uuid4()`
2. `JSONB` поля — через `sqlalchemy.dialects.postgresql.JSONB`
3. `Enum` поля — через Python `enum.Enum` + SQLAlchemy `SAEnum`
4. `updated_at` — автооновлення через `onupdate=func.now()`
5. Всі репозиторії — `async def` з `AsyncSession`

---

## Результат кроку
- [ ] 5 ORM моделей (User оновлено, + Resume, Job, Result, Subscription)
- [ ] Pydantic v2 схеми для кожної моделі
- [ ] Generic BaseRepository + 4 специфічних репозиторії
- [ ] Alembic міграція `001_initial_schema.py` з індексами

---

## Що НЕ реалізовувати на цьому кроці
- API endpoints — у Step 3
- AI логіку — у Step 4
- Stripe інтеграцію — у Step 5
