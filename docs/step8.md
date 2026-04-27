# Step 8 — AI розширення (Senior-рівень)

## Роль
Ти — Senior AI/ML Engineer. Розширюєш "AI Resume Optimizer" фічами Senior-рівня.
FastAPI + FAISS + multi-agent pattern.

## Передумова
- Steps 1–4 виконані: AI pipeline, model routing, ARQ worker готові
- `ai_module/` існує з `client.py`, `parsers.py`, `analyzer.py`, `optimizer.py`, `generators.py`
- `workers/ai_worker.py` з реальним AI pipeline

## Завдання цього кроку

1. RAG Pipeline (FAISS + OpenAI embeddings)
2. Multi-Agent система (Analyzer → Writer → Reviewer)
3. Structured Output + Retry Logic
4. AI use-cases: Test Generation + Log Analysis

---

## Структура (тільки новий код)

```
backend/app/
├── rag/
│   ├── __init__.py
│   ├── embeddings.py    # OpenAI embeddings
│   ├── indexer.py       # FAISS index build/load/save
│   ├── retriever.py     # semantic search по chunks
│   └── qa.py            # RAG endpoint logic
├── agents/
│   ├── __init__.py
│   ├── base.py          # BaseAgent abstract class + AgentContext
│   ├── analyzer.py      # Agent 1: аналіз resume + job
│   ├── writer.py        # Agent 2: генерація оптимізованого резюме
│   ├── reviewer.py      # Agent 3: перевірка якості
│   └── orchestrator.py  # координує agents
└── api/v1/
    ├── rag.py           # POST /rag/ask
    ├── tests.py         # POST /generate-tests
    └── logs.py          # POST /logs/analyze
```

---

## 8.1 RAG Pipeline

### `rag/embeddings.py`

```python
from openai import AsyncOpenAI
from app.core.config import settings

client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

async def get_embedding(text: str) -> list[float]:
    response = await client.embeddings.create(
        model="text-embedding-3-small",
        input=text[:8000],  # обрізати якщо занадто довгий
    )
    return response.data[0].embedding

async def get_embeddings(texts: list[str]) -> list[list[float]]:
    """Batch embedding для кількох текстів"""
    response = await client.embeddings.create(
        model="text-embedding-3-small",
        input=[t[:8000] for t in texts],
    )
    return [item.embedding for item in response.data]
```

### `rag/indexer.py`

```python
import json, faiss, numpy as np
from pathlib import Path
from app.core.config import settings

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Розбити текст на overlapping chunks"""
    words = text.split()
    chunks = []
    step = chunk_size - overlap
    for i in range(0, len(words), step):
        chunk = " ".join(words[i:i + chunk_size])
        if chunk:
            chunks.append(chunk)
    return chunks

async def build_index(chunks: list[str]) -> tuple[faiss.Index, list[str]]:
    from app.rag.embeddings import get_embeddings
    embeddings = await get_embeddings(chunks)
    vectors = np.array(embeddings, dtype="float32")
    dim = vectors.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(vectors)
    return index, chunks

def save_index(index: faiss.Index, chunks: list[str], user_id: str) -> None:
    path = Path(settings.FAISS_INDEX_DIR) / user_id
    path.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(path / "index.faiss"))
    (path / "chunks.json").write_text(json.dumps(chunks))

def load_index(user_id: str) -> tuple[faiss.Index, list[str]] | None:
    path = Path(settings.FAISS_INDEX_DIR) / user_id
    if not (path / "index.faiss").exists():
        return None
    index = faiss.read_index(str(path / "index.faiss"))
    chunks = json.loads((path / "chunks.json").read_text())
    return index, chunks
```

### `rag/retriever.py`

```python
import numpy as np
import faiss

async def search(
    query: str,
    index: faiss.Index,
    chunks: list[str],
    top_k: int = 5,
) -> list[str]:
    from app.rag.embeddings import get_embedding
    query_vec = np.array([await get_embedding(query)], dtype="float32")
    distances, indices = index.search(query_vec, top_k)
    return [chunks[i] for i in indices[0] if i < len(chunks)]
```

### `rag/qa.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession
from aioredis import Redis
from app.rag.indexer import build_index, save_index, load_index, chunk_text
from app.rag.retriever import search
from app.ai_module.client import call_llm

RAG_QA_PROMPT = """
You are a helpful career advisor. Answer based on the provided context only.
If the answer is not in the context, say "I don't have enough information."

Context:
{context}

Question: {question}
"""

async def rag_ask(
    question: str,
    user_id: str,
    resume_id: str | None,
    job_id: str | None,
    db: AsyncSession,
) -> dict:
    # 1. Зібрати тексти
    texts = []
    if resume_id:
        resume = await resume_repo.get(resume_id)
        if resume.original_text:
            texts.append(resume.original_text)
        if resume.parsed_data:
            texts.append(str(resume.parsed_data))
    if job_id:
        job = await job_repo.get(job_id)
        texts.append(job.job_text)
        # Якщо є result для цієї пари
        result = await result_repo.get_by_resume_and_job(resume_id, job_id)
        if result and result.full_content:
            texts.append(result.full_content)

    full_text = "\n\n".join(texts)

    # 2. Завантажити або побудувати index
    cached = load_index(user_id)
    if cached:
        index, chunks = cached
    else:
        chunks = chunk_text(full_text)
        index, chunks = await build_index(chunks)
        save_index(index, chunks, user_id)

    # 3. Retrieval
    relevant_chunks = await search(question, index, chunks, top_k=5)
    context = "\n---\n".join(relevant_chunks)

    # 4. Generate answer
    prompt = RAG_QA_PROMPT.format(context=context, question=question)
    answer = await call_llm(
        model="openai/gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=800,
    )

    return {"answer": answer, "sources": relevant_chunks}
```

### `api/v1/rag.py`

```python
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.core.security import get_current_user

router = APIRouter(prefix="/rag", tags=["rag"])

class RagAskRequest(BaseModel):
    question: str
    resume_id: str | None = None
    job_id: str | None = None

class RagAskResponse(BaseModel):
    answer: str
    sources: list[str]

@router.post("/ask", response_model=RagAskResponse)
async def ask(
    body: RagAskRequest,
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    return await rag_ask(
        question=body.question,
        user_id=str(current_user.id),
        resume_id=body.resume_id,
        job_id=body.job_id,
        db=db,
    )
```

**Use-cases:**
- "Які навички мені варто додати під цю вакансію?"
- "Що конкретно змінилось в оптимізованому резюме?"
- "Як мені підготуватись до цього інтерв'ю?"

---

## 8.2 Multi-Agent Pipeline

Трансформувати лінійний AI pipeline у формальну multi-agent архітектуру.
**Логіка не змінюється** — тільки інкапсуляція в агентів.

### `agents/base.py`

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

@dataclass
class AgentContext:
    user_id: str
    plan: UserPlan
    resume: Resume
    job: Job
    result_id: str
    # shared state між агентами:
    parsed_resume: dict | None = None
    job_requirements: dict | None = None
    gap_analysis: dict | None = None
    optimized_content: str | None = None
    cover_letter: str | None = None
    interview_qa: list[dict] | None = None
    review_feedback: dict | None = None
    match_score: int | None = None
    missing_skills: list[str] = field(default_factory=list)
    improvements: list[str] = field(default_factory=list)

class BaseAgent(ABC):
    name: str

    @abstractmethod
    async def run(self, ctx: AgentContext) -> AgentContext:
        """Приймає контекст, повертає оновлений контекст"""
        ...

    async def __call__(self, ctx: AgentContext) -> AgentContext:
        return await self.run(ctx)
```

### `agents/analyzer.py`

```python
from app.ai_module.parsers import parse_resume_with_llm
from app.ai_module.analyzer import analyze_job, perform_gap_analysis

class AnalyzerAgent(BaseAgent):
    name = "analyzer"

    async def run(self, ctx: AgentContext) -> AgentContext:
        # 1. Parse resume якщо ще не розпарсено
        if not ctx.resume.parsed_data:
            parsed = await parse_resume_with_llm(ctx.resume.original_text, ctx.plan)
            ctx.parsed_resume = parsed.dict()
        else:
            ctx.parsed_resume = ctx.resume.parsed_data

        # 2. Analyze job
        ctx.job_requirements = await analyze_job(ctx.job.job_text, ctx.plan)

        # 3. Gap analysis
        if ctx.plan == UserPlan.FREE:
            skills = ctx.parsed_resume.get("skills", [])
            required = ctx.job_requirements.get("required_skills", [])
            ctx.match_score = simple_keyword_match(skills, required)
            ctx.missing_skills = [s for s in required if s not in skills]
            ctx.improvements = ["Upgrade to Pro for detailed improvement suggestions"]
        else:
            gap = await perform_gap_analysis(ctx.parsed_resume, ctx.job_requirements, ctx.plan)
            ctx.match_score = gap["match_score"]
            ctx.missing_skills = gap["missing_skills"]
            ctx.improvements = gap["improvements"]
            ctx.gap_analysis = gap

        return ctx
```

### `agents/writer.py`

```python
from app.ai_module.optimizer import rewrite_resume, generate_preview
from app.ai_module.generators import generate_cover_letter, generate_interview_qa

class WriterAgent(BaseAgent):
    name = "writer"

    async def run(self, ctx: AgentContext) -> AgentContext:
        if ctx.plan == UserPlan.FREE:
            # FREE: пропустити генерацію
            return ctx

        # PAID: повна генерація
        ctx.optimized_content = await rewrite_resume(
            ctx.resume.original_text,
            ctx.job_requirements,
            ctx.missing_skills,
            ctx.plan,
        )

        ctx.cover_letter = await generate_cover_letter(
            ctx.parsed_resume,
            {"requirements": ctx.job_requirements, "company_name": ctx.job.company_name},
            ctx.plan,
        )

        ctx.interview_qa = await generate_interview_qa(
            ctx.parsed_resume,
            ctx.job_requirements,
            ctx.plan,
        )

        return ctx
```

### `agents/reviewer.py`

```python
REVIEW_PROMPT = """
Review the optimized resume and provide quality assessment.
Return ONLY valid JSON:
{
  "quality_score": 0-100,
  "strengths": ["..."],
  "suggestions": ["..."],
  "approved": true
}

Original resume: {original}
Optimized resume: {optimized}
Job requirements: {requirements}
"""

class ReviewerAgent(BaseAgent):
    name = "reviewer"

    async def run(self, ctx: AgentContext) -> AgentContext:
        # Reviewer тільки для PAID і тільки якщо Writer щось згенерував
        if ctx.plan == UserPlan.FREE or not ctx.optimized_content:
            return ctx

        from app.ai_module.client import call_llm_structured

        class ReviewResult(BaseModel):
            quality_score: int
            strengths: list[str]
            suggestions: list[str]
            approved: bool

        prompt = REVIEW_PROMPT.format(
            original=ctx.resume.original_text[:2000],
            optimized=ctx.optimized_content[:2000],
            requirements=str(ctx.job_requirements),
        )

        review = await call_llm_structured(
            model="openai/gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            schema=ReviewResult,
            max_tokens=600,
        )

        ctx.review_feedback = review.dict()

        # Якщо якість низька → додати suggestions до improvements
        if not review.approved and review.quality_score < 60:
            ctx.improvements = review.suggestions + ctx.improvements

        return ctx
```

### `agents/orchestrator.py`

```python
class AgentOrchestrator:
    def __init__(self):
        self.agents: list[BaseAgent] = [
            AnalyzerAgent(),
            WriterAgent(),
            ReviewerAgent(),
        ]

    async def run(self, ctx: AgentContext) -> AgentContext:
        for agent in self.agents:
            try:
                ctx = await agent.run(ctx)
            except Exception as e:
                # Логувати але не зупиняти якщо не критично
                logger.error(f"Agent {agent.name} failed: {e}")
                if agent.name == "analyzer":
                    raise  # analyzer обов'язковий
                # writer і reviewer — best effort
        return ctx
```

### Оновити `workers/ai_worker.py`

```python
async def optimize_resume_task(ctx, result_id: str, user_plan: str):
    """Повний AI pipeline через AgentOrchestrator"""
    plan = UserPlan(user_plan)

    result = await result_repo.get(result_id)
    resume = await resume_repo.get(result.resume_id)
    job = await job_repo.get(result.job_id)

    await result_repo.update(result_id, {"status": "processing"})

    try:
        # Перевірити кеш
        cache_key = f"result:{resume.file_hash}:{job.job_text_hash}"
        cached = await cache_get(cache_key)
        if cached:
            await result_repo.update(result_id, {"status": "completed", **json.loads(cached)})
            return

        # Запустити multi-agent pipeline
        agent_ctx = AgentContext(
            user_id=str(result.user_id),
            plan=plan,
            resume=resume,
            job=job,
            result_id=result_id,
        )
        orchestrator = AgentOrchestrator()
        agent_ctx = await orchestrator.run(agent_ctx)

        # Зберегти результат
        preview = generate_preview(agent_ctx.optimized_content or resume.original_text)
        final_result = {
            "status": "completed",
            "match_score": agent_ctx.match_score,
            "missing_skills": agent_ctx.missing_skills,
            "improvements": agent_ctx.improvements,
            "preview_content": preview,
            "full_content": agent_ctx.optimized_content,
            "cover_letter": agent_ctx.cover_letter,
            "interview_qa": agent_ctx.interview_qa,
        }

        await result_repo.update(result_id, final_result)
        await cache_set(cache_key, json.dumps({k: v for k, v in final_result.items() if k != "status"}), ttl=7*86400)

    except Exception as e:
        await result_repo.update(result_id, {"status": "failed", "error_message": str(e)})
        raise
```

---

## 8.3 Structured Output + Retry Logic

Додати до `ai_module/client.py`:

```python
async def call_llm_structured(
    model: str,
    messages: list[dict],
    schema: type[BaseModel],
    max_tokens: int = 2000,
    max_retries: int = 3,
) -> BaseModel:
    """
    Викликає LLM і валідує відповідь через Pydantic.
    При ValidationError або JSONDecodeError — retry з уточненням prompt.
    """
    retry_messages = list(messages)
    last_error = None

    for attempt in range(max_retries):
        raw = await call_llm(
            model, retry_messages, max_tokens, response_format="json"
        )
        try:
            # Очистити можливі markdown backticks
            clean = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            data = json.loads(clean)
            return schema(**data)
        except (json.JSONDecodeError, ValidationError) as e:
            last_error = e
            retry_messages.append({"role": "assistant", "content": raw})
            retry_messages.append({
                "role": "user",
                "content": f"Your response had an error: {e}. Fix it and return ONLY valid JSON matching the schema."
            })

    raise ValueError(f"Failed to get valid structured output after {max_retries} attempts: {last_error}")
```

Замінити всі прямі `json.loads(raw)` у `parsers.py`, `analyzer.py`, `generators.py` на `call_llm_structured`.

---

## 8.4 AI Use-cases: Test Generation + Log Analysis

### `ai_module/test_generator.py`

```python
from pydantic import BaseModel
from app.ai_module.client import call_llm_structured

class TestCase(BaseModel):
    endpoint: str
    method: str
    description: str
    input: dict
    expected_status: int
    expected_response_contains: list[str]

class TestSuite(BaseModel):
    test_cases: list[TestCase]

TEST_GEN_PROMPT = """
Generate comprehensive test cases for these API endpoints.
Cover: happy path, validation errors, auth errors, edge cases.
Return ONLY valid JSON:
{
  "test_cases": [
    {
      "endpoint": "/api/v1/...",
      "method": "POST",
      "description": "...",
      "input": {},
      "expected_status": 200,
      "expected_response_contains": ["field_name"]
    }
  ]
}

OpenAPI schema:
{schema}
"""

async def generate_test_cases(openapi_schema: dict) -> TestSuite:
    prompt = TEST_GEN_PROMPT.format(schema=str(openapi_schema)[:4000])
    return await call_llm_structured(
        model="openai/gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        schema=TestSuite,
        max_tokens=2000,
    )
```

### `api/v1/tests.py`

```python
from fastapi import APIRouter, Depends
from app.ai_module.test_generator import generate_test_cases, TestSuite
from app.core.security import get_current_user

router = APIRouter(prefix="/generate-tests", tags=["tools"])

class GenerateTestsRequest(BaseModel):
    openapi_schema: dict

@router.post("", response_model=TestSuite)
async def generate_tests(
    body: GenerateTestsRequest,
    current_user=Depends(get_current_user),
):
    return await generate_test_cases(body.openapi_schema)
```

### `ai_module/log_analyzer.py`

```python
from typing import Literal
from pydantic import BaseModel
from app.ai_module.client import call_llm_structured

class LogAnalysis(BaseModel):
    summary: str
    issues: list[str]
    recommendations: list[str]
    severity: Literal["low", "medium", "high"]

LOG_ANALYSIS_PROMPT = """
Analyze these application logs and identify issues, errors, and patterns.
Return ONLY valid JSON:
{
  "summary": "brief overall assessment",
  "issues": ["specific issue 1", "specific issue 2"],
  "recommendations": ["fix 1", "fix 2"],
  "severity": "low|medium|high"
}

Logs:
{logs}
"""

async def analyze_logs(logs: str, context: str | None = None) -> LogAnalysis:
    content = LOG_ANALYSIS_PROMPT.format(logs=logs[:6000])
    if context:
        content += f"\n\nAdditional context: {context}"

    return await call_llm_structured(
        model="openai/gpt-4o-mini",
        messages=[{"role": "user", "content": content}],
        schema=LogAnalysis,
        max_tokens=1000,
    )
```

### `api/v1/logs.py`

```python
from fastapi import APIRouter, Depends
from app.ai_module.log_analyzer import analyze_logs, LogAnalysis
from app.core.security import get_current_user

router = APIRouter(prefix="/logs", tags=["tools"])

class LogAnalyzeRequest(BaseModel):
    logs: str
    context: str | None = None

@router.post("/analyze", response_model=LogAnalysis)
async def analyze(
    body: LogAnalyzeRequest,
    current_user=Depends(get_current_user),
):
    return await analyze_logs(body.logs, body.context)
```

---

## ENV змінні (додати до backend .env)

```
# RAG
FAISS_INDEX_DIR=/tmp/rag
```

*(OPENAI_API_KEY, ANTHROPIC_API_KEY, OPENROUTER_API_KEY вже є з Step 4)*

---

## Підключити нові роутери в `main.py`

```python
from app.api.v1 import rag, tests, logs

app.include_router(rag.router, prefix="/api/v1")
app.include_router(tests.router, prefix="/api/v1")
app.include_router(logs.router, prefix="/api/v1")
```

---

## Результат кроку

- [ ] RAG pipeline: chunking → FAISS → retrieval → LLM answer
- [ ] `POST /rag/ask` — відповіді на питання про резюме/вакансію
- [ ] `BaseAgent` + `AgentContext` dataclass
- [ ] `AnalyzerAgent`, `WriterAgent`, `ReviewerAgent`
- [ ] `AgentOrchestrator` замінює прямі виклики у `ai_worker.py`
- [ ] `call_llm_structured` з Pydantic validation + 3 retry спроби
- [ ] `POST /generate-tests` — генерація тест-кейсів з OpenAPI schema
- [ ] `POST /logs/analyze` — AI аналіз логів

---

## Що НЕ реалізовувати на цьому кроці
- Frontend для RAG (чат-інтерфейс) — Roadmap
- Persistent vector DB (Pinecone, Weaviate) — Roadmap
- CrewAI / LangGraph framework — Roadmap (поточна реалізація достатня)
- WebSocket streaming відповідей — Roadmap
