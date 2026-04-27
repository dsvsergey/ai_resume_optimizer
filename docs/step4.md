# Step 4 — AI Модуль та Model Routing

## Роль
Ти — Senior AI/ML Engineer. Реалізуєш AI pipeline для "AI Resume Optimizer".
LLM провайдери: OpenAI, Anthropic, OpenRouter. Task queue: ARQ.

## Передумова
- Step 3 виконано: ARQ worker існує з MOCK pipeline
- `workers/ai_worker.py` → `optimize_resume_task` повертає mock дані
- Заміни mock на реальні AI виклики

---

## Завдання цього кроку

1. Реалізуй `ai_module/` — всі AI функції
2. Реалізуй Model Router (TASK_MODEL_MAP)
3. Замінити MOCK у `ai_worker.py` на реальний pipeline
4. Додати OCR для сканованих PDF

---

## Структура

```
backend/app/ai_module/
├── __init__.py
├── router.py        # TASK_MODEL_MAP + get_model_for_task()
├── client.py        # уніфікований LLM клієнт (OpenAI/Anthropic/OpenRouter)
├── parsers.py       # PDF/DOCX → structured JSON (з LLM)
├── analyzer.py      # skill matching + gap analysis
├── optimizer.py     # resume rewriting
└── generators.py    # cover letter + interview Q&A
```

---

## `ai_module/router.py`

```python
from enum import Enum

class UserPlan(str, Enum):
    FREE = "FREE"
    PAID = "PAID"

# Точна таблиця маршрутизації — не змінювати без погодження
TASK_MODEL_MAP = {
    # cheap — всі плани
    "parse_resume":   {"FREE": "openrouter/mistralai/mistral-7b-instruct",
                       "PAID": "openrouter/mistralai/mistral-7b-instruct"},
    "extract_skills": {"FREE": "openrouter/mistralai/mistral-7b-instruct",
                       "PAID": "openrouter/mistralai/mistral-7b-instruct"},

    # medium
    "analyze_job":    {"FREE": "openrouter/mistralai/mistral-7b-instruct",
                       "PAID": "openai/gpt-4o-mini"},
    "gap_analysis":   {"FREE": None,
                       "PAID": "openai/gpt-4o-mini"},

    # premium — тільки paid
    "rewrite_resume": {"FREE": None,
                       "PAID": "anthropic/claude-sonnet-4-5"},
    "cover_letter":   {"FREE": None,
                       "PAID": "anthropic/claude-sonnet-4-5"},
    "interview_prep": {"FREE": None,
                       "PAID": "openai/gpt-4o"},
}

def get_model(task: str, plan: UserPlan) -> str | None:
    """Повертає model string або None якщо задача недоступна на плані"""
    return TASK_MODEL_MAP.get(task, {}).get(plan.value)

def require_model(task: str, plan: UserPlan) -> str:
    """Як get_model, але raise HTTP 402 якщо недоступно"""
    model = get_model(task, plan)
    if model is None:
        raise HTTPException(
            status_code=402,
            detail={"upgrade_required": True, "feature": task}
        )
    return model
```

---

## `ai_module/client.py`

Уніфікований клієнт для трьох провайдерів через один інтерфейс:

```python
async def call_llm(
    model: str,
    messages: list[dict],
    max_tokens: int = 2000,
    temperature: float = 0.3,
    response_format: Literal["text", "json"] = "text",
) -> str:
    """
    Визначає провайдера за префіксом model:
      "openai/..."      → OpenAI API
      "anthropic/..."   → Anthropic API
      "openrouter/..."  → OpenRouter API (openai-сумісний)

    response_format="json" → додати system інструкцію повертати тільки JSON
    Повертає str (text або JSON string)
    """

# Ліміти токенів за задачами (щоб контролювати витрати):
TOKEN_LIMITS = {
    "parse_resume":   500,
    "extract_skills": 300,
    "analyze_job":    800,
    "gap_analysis":   600,
    "rewrite_resume": 3000,
    "cover_letter":   1500,
    "interview_prep": 2000,
}
```

---

## `ai_module/parsers.py`

```python
PARSE_RESUME_PROMPT = """
Analyze the resume text and extract structured information.
Return ONLY valid JSON, no markdown, no explanation.

Schema:
{
  "name": "string or null",
  "email": "string or null",
  "skills": ["skill1", "skill2"],
  "experience": [
    { "title": "", "company": "", "duration": "", "description": "" }
  ],
  "education": [
    { "degree": "", "institution": "", "year": "" }
  ],
  "summary": "string or null"
}

Resume text:
{resume_text}
"""

async def parse_resume_with_llm(
    text: str, plan: UserPlan
) -> ParsedResumeData:
    model = get_model("parse_resume", plan)
    prompt = PARSE_RESUME_PROMPT.format(resume_text=text[:4000])
    raw = await call_llm(model, [{"role": "user", "content": prompt}],
                         max_tokens=TOKEN_LIMITS["parse_resume"],
                         response_format="json")
    return ParsedResumeData(**json.loads(raw))

async def parse_scanned_pdf(content: bytes) -> str:
    """OCR через pytesseract для сканованих PDF"""
    # pdf2image → PIL Image → pytesseract.image_to_string
    # Повернути plain text
```

---

## `ai_module/analyzer.py`

```python
ANALYZE_JOB_PROMPT = """
Extract structured requirements from this job description.
Return ONLY valid JSON:
{
  "required_skills": ["skill1"],
  "nice_to_have": ["skill2"],
  "experience_level": "junior|mid|senior",
  "keywords": ["keyword1"]
}

Job description:
{job_text}
"""

GAP_ANALYSIS_PROMPT = """
Compare the candidate's skills with job requirements.
Return ONLY valid JSON:
{
  "match_score": 0-100,
  "matched_skills": ["skill1"],
  "missing_skills": ["skill2"],
  "improvements": ["suggestion1", "suggestion2"]
}

Candidate skills: {candidate_skills}
Required skills: {required_skills}
"""

async def analyze_job(job_text: str, plan: UserPlan) -> dict:
    model = require_model("analyze_job", plan)
    # ... call_llm з ANALYZE_JOB_PROMPT

async def perform_gap_analysis(
    parsed_resume: dict, job_requirements: dict, plan: UserPlan
) -> dict:
    model = require_model("gap_analysis", plan)
    # ... call_llm з GAP_ANALYSIS_PROMPT
```

---

## `ai_module/optimizer.py`

```python
REWRITE_RESUME_PROMPT = """
You are an expert resume writer. Rewrite the resume to maximize
match with the job description. Keep all facts accurate.
Emphasize relevant skills. Use strong action verbs.
Incorporate keywords naturally.

Original resume:
{original_resume}

Job requirements:
{job_requirements}

Missing skills to address: {missing_skills}

Return the complete rewritten resume as plain text.
"""

async def rewrite_resume(
    original_text: str,
    job_requirements: dict,
    missing_skills: list[str],
    plan: UserPlan
) -> str:
    model = require_model("rewrite_resume", plan)
    # ... call_llm з REWRITE_RESUME_PROMPT

def generate_preview(full_content: str) -> str:
    """Перші 200 символів для free preview"""
    return full_content[:200] + "..." if len(full_content) > 200 else full_content
```

---

## `ai_module/generators.py`

```python
COVER_LETTER_PROMPT = """
Write a professional cover letter for this position.
Tone: confident, specific, concise (3 paragraphs).

Candidate: {candidate_name}
Position: {job_title} at {company_name}
Key skills: {skills}
Job requirements: {requirements}
"""

INTERVIEW_QA_PROMPT = """
Generate 5 likely interview questions for this position with
model answers based on the candidate's background.
Return ONLY valid JSON array:
[{ "question": "...", "answer": "..." }]

Job requirements: {requirements}
Candidate background: {background}
"""

async def generate_cover_letter(
    parsed_resume: dict,
    job_info: dict,
    plan: UserPlan
) -> str:
    model = require_model("cover_letter", plan)
    # ...

async def generate_interview_qa(
    parsed_resume: dict,
    job_requirements: dict,
    plan: UserPlan
) -> list[dict]:
    model = require_model("interview_prep", plan)
    # ...
```

---

## `workers/ai_worker.py` — замінити MOCK на реальний pipeline

```python
async def optimize_resume_task(ctx, result_id: str, user_plan: str):
    """Повний AI pipeline"""
    plan = UserPlan(user_plan)

    # 1. Завантажити result + resume + job з БД
    result = await result_repo.get(result_id)
    resume = await resume_repo.get(result.resume_id)
    job = await job_repo.get(result.job_id)

    await result_repo.update(result_id, {"status": "processing"})

    try:
        # 2. Parse resume (якщо ще не розпарсено)
        if not resume.parsed_data:
            parsed = await parse_resume_with_llm(resume.original_text, plan)
            await resume_repo.update(resume.id, {"parsed_data": parsed.dict()})
        else:
            parsed = ParsedResumeData(**resume.parsed_data)

        # 3. Analyze job
        job_req = await analyze_job(job.job_text, plan)
        await job_repo.update(job.id, {"requirements": job_req})

        # 4. Gap analysis (FREE отримує базовий, PAID — детальний)
        if plan == UserPlan.FREE:
            match_score = simple_keyword_match(parsed.skills, job_req["required_skills"])
            missing = [s for s in job_req["required_skills"] if s not in parsed.skills]
            improvements = ["Upgrade to Pro for detailed improvement suggestions"]
            full_content = None
            cover_letter = None
            interview_qa = None
        else:
            gap = await perform_gap_analysis(parsed.dict(), job_req, plan)
            match_score = gap["match_score"]
            missing = gap["missing_skills"]
            improvements = gap["improvements"]
            full_content = await rewrite_resume(resume.original_text, job_req, missing, plan)
            cover_letter = await generate_cover_letter(parsed.dict(), {"requirements": job_req, "company_name": job.company_name}, plan)
            interview_qa = await generate_interview_qa(parsed.dict(), job_req, plan)

        # 5. Preview для free
        preview = generate_preview(full_content or resume.original_text)

        await result_repo.update(result_id, {
            "status": "completed",
            "match_score": match_score,
            "missing_skills": missing,
            "improvements": improvements,
            "preview_content": preview,
            "full_content": full_content,
            "cover_letter": cover_letter,
            "interview_qa": interview_qa,
        })

    except Exception as e:
        await result_repo.update(result_id, {
            "status": "failed",
            "error_message": str(e)
        })
        raise

def simple_keyword_match(candidate_skills: list, required_skills: list) -> int:
    """Базовий match для FREE плану без LLM"""
    if not required_skills:
        return 0
    matched = sum(1 for s in required_skills
                  if any(s.lower() in cs.lower() for cs in candidate_skills))
    return int(matched / len(required_skills) * 100)
```

---

## ENV змінні (додати до backend .env)

```
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
OPENROUTER_API_KEY=sk-or-...
```

---

## Кешування результатів AI (оптимізація витрат)

```python
# У ai_worker.py перед запуском pipeline:
cache_key = f"result:{resume.file_hash}:{job.job_text_hash}"
cached = await cache_get(cache_key)
if cached:
    # повернути кешований результат без AI виклику
    await result_repo.update(result_id, {"status": "completed", **json.loads(cached)})
    return

# Після pipeline:
await cache_set(cache_key, json.dumps(final_result), ttl=7*86400)
```

---

## Результат кроку
- [ ] `ai_module/` з 5 файлами
- [ ] Уніфікований LLM клієнт (3 провайдери)
- [ ] TASK_MODEL_MAP з `require_model()` / `get_model()`
- [ ] Реальний AI pipeline у ARQ worker
- [ ] FREE vs PAID логіка розгалуження
- [ ] OCR для сканованих PDF
- [ ] Redis кешування результатів (TTL 7 днів)
- [ ] Дедуплікація по `(resume_hash + job_hash)`

---

## Що НЕ реалізовувати на цьому кроці
- Stripe — Step 5
- Frontend — Steps 6–7
