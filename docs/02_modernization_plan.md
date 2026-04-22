# План модернізації архітектури: AI Resume Optimizer

## Мета

Перейти від поточної "layered by file type" структури до **Pragmatic Layered Architecture**
без переписування всього проекту. Зміни ітеративні та зворотно сумісні.

---

## Цільова структура

```
backend/app/
│
├── domain/                         ← НОВИЙ ШАР (чиста бізнес-логіка)
│   ├── entities/                   # dataclasses без ORM залежностей
│   │   ├── user.py
│   │   ├── resume.py
│   │   ├── job.py
│   │   └── result.py
│   ├── ports/                      # абстрактні інтерфейси (Protocols)
│   │   ├── repositories.py         # IResumeRepo, IJobRepo, IResultRepo...
│   │   ├── llm.py                  # ILLMClient
│   │   ├── storage.py              # IStorageService
│   │   └── cache.py                # ICacheService
│   └── services/                   # чиста domain логіка (без framework)
│       ├── matching.py             # skill matching алгоритми
│       └── deduplication.py        # хеш-дедуплікація
│
├── application/                    ← НОВИЙ ШАР (Use Cases / оркестрація)
│   ├── use_cases/
│   │   ├── upload_resume.py        # UploadResumeUseCase
│   │   ├── create_job.py           # CreateJobUseCase
│   │   ├── optimize_resume.py      # OptimizeResumeUseCase
│   │   ├── get_result.py           # GetResultUseCase
│   │   └── upgrade_plan.py         # UpgradePlanUseCase
│   └── dtos/                       # вхідні/вихідні дані Use Cases
│       ├── resume_dto.py
│       └── result_dto.py
│
├── infrastructure/                 ← ПЕРЕЙМЕНОВАНИЙ / реорганізований
│   ├── db/
│   │   ├── models/                 # SQLAlchemy ORM (колишній models/)
│   │   └── repositories/          # реалізації IRepo (колишній repositories/)
│   ├── ai/
│   │   ├── llm_client.py           # реалізація ILLMClient
│   │   └── providers/              # openai.py, anthropic.py, openrouter.py
│   ├── storage/
│   │   └── supabase_storage.py     # реалізація IStorageService
│   ├── cache/
│   │   └── redis_cache.py          # реалізація ICacheService
│   └── external/
│       └── stripe_client.py
│
├── api/v1/                         ← ТОНКИЙ шар (тільки HTTP)
│   ├── resume.py
│   ├── job.py
│   ├── optimize.py
│   ├── tasks.py
│   ├── export.py
│   └── billing.py
│
├── workers/                        ← делегують до Use Cases
│   └── ai_worker.py
│
├── ai_module/                      ← залишається (перейде під infrastructure/ai/)
├── agents/                         ← залишається
├── rag/                            ← залишається
├── billing_module/                 ← залишається
└── core/                           ← залишається
```

---

## Ітерація 1 — Ports (інтерфейси) `domain/ports/`

Найважливіший крок. Дозволяє тестувати без реальних залежностей.

### `domain/ports/repositories.py`

```python
from typing import Protocol, runtime_checkable
from uuid import UUID
from app.domain.entities.resume import ResumeEntity
from app.domain.entities.job import JobEntity
from app.domain.entities.result import ResultEntity


@runtime_checkable
class IResumeRepository(Protocol):
    async def get(self, id: UUID) -> ResumeEntity | None: ...
    async def get_by_hash(self, file_hash: str) -> ResumeEntity | None: ...
    async def create(self, data: dict) -> ResumeEntity: ...
    async def update(self, id: UUID, data: dict) -> ResumeEntity: ...
    async def list_by_user(self, user_id: UUID) -> list[ResumeEntity]: ...


@runtime_checkable
class IJobRepository(Protocol):
    async def get(self, id: UUID) -> JobEntity | None: ...
    async def create(self, data: dict) -> JobEntity: ...
    async def update(self, id: UUID, data: dict) -> JobEntity: ...


@runtime_checkable
class IResultRepository(Protocol):
    async def get(self, id: UUID) -> ResultEntity | None: ...
    async def get_by_task_id(self, task_id: str) -> ResultEntity | None: ...
    async def get_by_resume_and_job(
        self, resume_id: UUID, job_id: UUID
    ) -> ResultEntity | None: ...
    async def create(self, data: dict) -> ResultEntity: ...
    async def update(self, id: UUID, data: dict) -> ResultEntity: ...
```

### `domain/ports/llm.py`

```python
from typing import Protocol, Literal


@runtime_checkable
class ILLMClient(Protocol):
    async def complete(
        self,
        messages: list[dict],
        max_tokens: int = 2000,
        temperature: float = 0.3,
        response_format: Literal["text", "json"] = "text",
    ) -> str: ...


@runtime_checkable
class ILLMRouter(Protocol):
    def get_model(self, task: str, plan: str) -> str | None: ...
    def require_model(self, task: str, plan: str) -> str: ...
```

### `domain/ports/storage.py`

```python
from typing import Protocol
from fastapi import UploadFile


@runtime_checkable
class IStorageService(Protocol):
    async def upload(self, file: UploadFile, path: str) -> str: ...
    async def download(self, url: str) -> bytes: ...
    async def delete(self, url: str) -> None: ...
```

### `domain/ports/cache.py`

```python
from typing import Protocol


@runtime_checkable
class ICacheService(Protocol):
    async def get(self, key: str) -> str | None: ...
    async def set(self, key: str, value: str, ttl: int | None = None) -> None: ...
    async def delete(self, key: str) -> None: ...
    async def increment(self, key: str) -> int: ...
    async def expire(self, key: str, ttl: int) -> None: ...
```

---

## Ітерація 2 — Domain Entities

Dataclasses без ORM — чиста Python логіка.

### `domain/entities/result.py`

```python
from dataclasses import dataclass, field
from uuid import UUID
from datetime import datetime
from enum import Enum


class ResultStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class ResultEntity:
    id: UUID
    user_id: UUID
    resume_id: UUID
    job_id: UUID
    status: ResultStatus
    task_id: str | None = None
    match_score: int | None = None
    missing_skills: list[str] = field(default_factory=list)
    improvements: list[str] = field(default_factory=list)
    preview_content: str | None = None
    full_content: str | None = None
    cover_letter: str | None = None
    interview_qa: list[dict] = field(default_factory=list)
    error_message: str | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def is_accessible_for_plan(self, plan: str) -> bool:
        """Domain логіка: що доступно на якому плані"""
        if plan == "PAID":
            return True
        # FREE: тільки preview
        return self.full_content is None

    def to_preview(self) -> "ResultEntity":
        """Повернути версію без платного контенту"""
        from dataclasses import replace
        return replace(
            self,
            full_content=None,
            cover_letter=None,
            interview_qa=[],
        )
```

---

## Ітерація 3 — Use Cases `application/use_cases/`

Серце змін. Use Case знає тільки про Ports — не про SQLAlchemy, Redis, конкретні LLM.

### `application/use_cases/optimize_resume.py`

```python
from dataclasses import dataclass
from uuid import UUID
from app.domain.ports.repositories import IResumeRepository, IJobRepository, IResultRepository
from app.domain.ports.cache import ICacheService
from app.domain.entities.result import ResultEntity, ResultStatus
from app.domain.services.deduplication import check_duplicate
import uuid, json


@dataclass
class OptimizeResumeInput:
    user_id: UUID
    resume_id: UUID
    job_id: UUID
    session_id: str
    user_plan: str


@dataclass
class OptimizeResumeOutput:
    task_id: str
    result_id: UUID
    deduplicated: bool = False


class OptimizeResumeUseCase:
    """
    Оркеструє запуск оптимізації резюме.
    Не знає про HTTP, SQLAlchemy, Redis — тільки про інтерфейси.
    """

    def __init__(
        self,
        resume_repo: IResumeRepository,
        job_repo: IJobRepository,
        result_repo: IResultRepository,
        cache: ICacheService,
        task_enqueuer,  # callable: async (result_id, plan) -> task_id
    ):
        self.resume_repo = resume_repo
        self.job_repo = job_repo
        self.result_repo = result_repo
        self.cache = cache
        self.task_enqueuer = task_enqueuer

    async def execute(self, input: OptimizeResumeInput) -> OptimizeResumeOutput:
        # 1. Перевірити ownership
        resume = await self.resume_repo.get(input.resume_id)
        if not resume or resume.user_id != input.user_id:
            raise PermissionError("Resume not found or access denied")

        job = await self.job_repo.get(input.job_id)
        if not job or job.user_id != input.user_id:
            raise PermissionError("Job not found or access denied")

        # 2. Дедуплікація
        existing = await self.result_repo.get_by_resume_and_job(
            input.resume_id, input.job_id
        )
        if existing and existing.status == ResultStatus.COMPLETED:
            return OptimizeResumeOutput(
                task_id=existing.task_id or str(existing.id),
                result_id=existing.id,
                deduplicated=True,
            )

        # 3. Створити Result з pending статусом
        task_id = str(uuid.uuid4())
        result = await self.result_repo.create({
            "user_id": input.user_id,
            "resume_id": input.resume_id,
            "job_id": input.job_id,
            "task_id": task_id,
            "status": ResultStatus.PENDING,
        })

        # 4. Поставити в чергу
        await self.task_enqueuer(str(result.id), input.user_plan)

        return OptimizeResumeOutput(task_id=task_id, result_id=result.id)
```

### `application/use_cases/get_result.py`

```python
@dataclass
class GetResultInput:
    result_id: UUID
    user_id: UUID
    user_plan: str


class GetResultUseCase:
    def __init__(self, result_repo: IResultRepository):
        self.result_repo = result_repo

    async def execute(self, input: GetResultInput) -> ResultEntity:
        result = await self.result_repo.get(input.result_id)

        if not result:
            raise LookupError("Result not found")

        if result.user_id != input.user_id:
            raise PermissionError("Access denied")

        # Domain логіка видачі контенту залежно від плану
        if input.user_plan == "FREE":
            return result.to_preview()

        return result
```

---

## Ітерація 4 — Тонкі роутери

Роутери тепер тільки: розпарсити HTTP → викликати Use Case → повернути response.

### `api/v1/optimize.py` — ПІСЛЯ рефакторингу

```python
from fastapi import APIRouter, Depends
from app.application.use_cases.optimize_resume import (
    OptimizeResumeUseCase, OptimizeResumeInput
)
from app.api.dependencies import get_optimize_use_case, get_current_user

router = APIRouter()


@router.post("/optimize-resume")
async def optimize_resume(
    body: OptimizeResumeRequest,
    current_user=Depends(get_current_user),
    use_case: OptimizeResumeUseCase = Depends(get_optimize_use_case),
):
    result = await use_case.execute(OptimizeResumeInput(
        user_id=current_user.id,
        resume_id=body.resume_id,
        job_id=body.job_id,
        session_id=body.session_id,
        user_plan=current_user.plan,
    ))
    return {"task_id": result.task_id, "result_id": str(result.result_id)}
```

**Порівняння кількості відповідальностей:**

| | До | Після |
|---|---|---|
| `optimize.py` роутер | 5 відповідальностей | 1 (HTTP parsing + response) |
| `OptimizeResumeUseCase` | не існував | 1 (оркестрація) |
| Тестабельність | потребує DB + Redis | тільки mock інтерфейсів |

---

## Ітерація 5 — Dependency Injection через `api/dependencies.py`

```python
from functools import lru_cache
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis

from app.core.database import get_db
from app.core.cache import get_redis
from app.infrastructure.db.repositories.resume_repo import SQLAlchemyResumeRepo
from app.infrastructure.db.repositories.result_repo import SQLAlchemyResultRepo
from app.infrastructure.cache.redis_cache import RedisCacheService
from app.application.use_cases.optimize_resume import OptimizeResumeUseCase
from app.workers.ai_worker import enqueue_optimize_task


def get_optimize_use_case(
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> OptimizeResumeUseCase:
    return OptimizeResumeUseCase(
        resume_repo=SQLAlchemyResumeRepo(db),
        job_repo=SQLAlchemyJobRepo(db),
        result_repo=SQLAlchemyResultRepo(db),
        cache=RedisCacheService(redis),
        task_enqueuer=enqueue_optimize_task,
    )
```

---

## Ітерація 6 — Worker делегує до Use Case

### `workers/ai_worker.py` — ПІСЛЯ рефакторингу

```python
async def optimize_resume_task(ctx, result_id: str, user_plan: str):
    """
    Worker тепер тонкий — делегує всю логіку до Application Layer.
    Знає тільки про: отримати залежності → викликати use case.
    """
    db = ctx['db']
    redis = ctx['redis']

    # Зібрати залежності
    resume_repo = SQLAlchemyResumeRepo(db)
    job_repo = SQLAlchemyJobRepo(db)
    result_repo = SQLAlchemyResultRepo(db)
    cache = RedisCacheService(redis)
    llm = LLMClientAdapter()

    # Викликати Application Service
    pipeline = AIOptimizationPipeline(
        resume_repo=resume_repo,
        job_repo=job_repo,
        result_repo=result_repo,
        cache=cache,
        llm=llm,
        orchestrator=AgentOrchestrator(),
    )

    await pipeline.run(result_id=result_id, user_plan=user_plan)
```

---

## Ітерація 7 — LLM як Adapter (Infrastructure)

### `infrastructure/ai/llm_client.py`

```python
from app.domain.ports.llm import ILLMClient


class LLMClientAdapter:
    """
    Реалізує ILLMClient.
    Знає про конкретні провайдери — ця деталь не витікає в domain.
    """

    async def complete(self, messages, max_tokens=2000,
                       temperature=0.3, response_format="text") -> str:
        # логіка з поточного ai_module/client.py
        ...

    def _get_provider(self, model: str):
        if model.startswith("openai/"):
            return self._call_openai
        elif model.startswith("anthropic/"):
            return self._call_anthropic
        elif model.startswith("openrouter/"):
            return self._call_openrouter
        raise ValueError(f"Unknown provider for model: {model}")
```

---

## Тестування після рефакторингу

Головна перевага: Use Cases тестуються без реальної БД або LLM.

```python
# tests/use_cases/test_optimize_resume.py

import pytest
from unittest.mock import AsyncMock, MagicMock
from app.application.use_cases.optimize_resume import (
    OptimizeResumeUseCase, OptimizeResumeInput
)


@pytest.fixture
def mock_repos():
    resume_repo = AsyncMock()
    resume_repo.get.return_value = MagicMock(user_id=USER_ID, id=RESUME_ID)

    job_repo = AsyncMock()
    job_repo.get.return_value = MagicMock(user_id=USER_ID, id=JOB_ID)

    result_repo = AsyncMock()
    result_repo.get_by_resume_and_job.return_value = None
    result_repo.create.return_value = MagicMock(id=RESULT_ID, task_id="task-1")

    return resume_repo, job_repo, result_repo


async def test_optimize_creates_pending_result(mock_repos):
    resume_repo, job_repo, result_repo = mock_repos
    enqueuer = AsyncMock()

    use_case = OptimizeResumeUseCase(
        resume_repo=resume_repo,
        job_repo=job_repo,
        result_repo=result_repo,
        cache=AsyncMock(),
        task_enqueuer=enqueuer,
    )

    output = await use_case.execute(OptimizeResumeInput(
        user_id=USER_ID, resume_id=RESUME_ID,
        job_id=JOB_ID, session_id="s1", user_plan="FREE"
    ))

    assert output.result_id == RESULT_ID
    enqueuer.assert_awaited_once()


async def test_optimize_deduplicates_completed_result(mock_repos):
    resume_repo, job_repo, result_repo = mock_repos
    existing = MagicMock(status="completed", id=RESULT_ID, task_id="existing-task")
    result_repo.get_by_resume_and_job.return_value = existing

    use_case = OptimizeResumeUseCase(...)
    output = await use_case.execute(...)

    assert output.deduplicated is True
    result_repo.create.assert_not_called()  # не створювати новий
```

---

## Порядок виконання рефакторингу

```
Тиждень 1: Ітерації 1–2 (Ports + Entities)
  └─ Не ламає нічого. Тільки нові файли.

Тиждень 2: Ітерація 3 (Use Cases для optimize + get_result)
  └─ Паралельно з поточним кодом. Use Cases ще не підключені до роутерів.

Тиждень 3: Ітерації 4–5 (DI + тонкі роутери)
  └─ Підключити Use Cases до 2–3 роутерів. Перевірити що API не змінився.

Тиждень 4: Ітерації 6–7 (Worker + LLM Adapter)
  └─ Найризикованіше. Повне regression тестування AI pipeline.

Тиждень 5: Покрити Use Cases unit тестами
  └─ Тепер це швидко — mock інтерфейсів, без реального DB/Redis.
```

---

## Що НЕ треба робити

- ❌ Не переносити все одразу — ітеративно
- ❌ Не робити `domain/` залежним від FastAPI або SQLAlchemy
- ❌ Не дублювати схеми: Pydantic schemas для HTTP, domain entities для логіки
- ❌ Не робити Use Cases singleton через `@lru_cache` — вони stateful через DB session

---

## Підсумок

| Метрика | До | Після |
|---|---|---|
| Відповідальностей у роутері | 3–5 | 1 |
| Тестабельність domain логіки | Низька (потребує DB) | Висока (тільки mock) |
| Залежність від конкретних LLM | Пряма у domain | Тільки в infrastructure/ |
| Час на додавання нового Use Case | — | ~30 хв (шаблон є) |
| Здатність змінити провайдера (OpenAI → Gemini) | Зміни по всьому коду | 1 файл в infrastructure/ |
