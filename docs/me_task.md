# Що потрібно від мене на поточному етапі реалізації

## 🔑 1. API ключі для LLM провайдерів

Для **реальної AI оптимізації** потрібен хоча б один ключ:

**Мінімум (працює FREE план):**
```
OPENROUTER_API_KEY=sk-or-...
```
→ Дозволить: parse resume, extract skills, analyze job (mistral-7b)

**Повний набір (працює PAID план):**
```
OPENROUTER_API_KEY=sk-or-...
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
```
→ Додасть: gap analysis, resume rewrite, cover letter, interview Q&A

> 💡 **Отримати:**
> - OpenRouter: [openrouter.ai/keys](https://openrouter.ai/keys)
> - OpenAI: [platform.openai.com/api-keys](https://platform.openai.com/api-keys)
> - Anthropic: [console.anthropic.com/keys](https://console.anthropic.com/keys)

---

## 🗄️ 2. Інфраструктура (якщо ще не запущено)

```bash
# PostgreSQL + Redis через Docker
docker-compose up -d
```

---

## ⚙️ 3. .env файл (бекенд)

Скопіювати та заповнити:
```bash
cp backend/.env.example backend/.env
# Додати API ключі
```

---

## ✅ Після цього можна:

| Дія | Команда |
|---|---|
| Запустити API | `cd backend && uvicorn app.main:app --reload` |
| Swagger UI | `http://localhost:8000/docs` |
| Запустити AI worker | `cd backend && python -m arq app.workers.ai_worker.WorkerSettings` |
| Фронтенд | `cd frontend && npm run dev` |

---

## 📋 Що вже готово (Steps 1–4):

- ✅ Auth (Google OAuth + JWT)
- ✅ 5 DB моделей + міграція
- ✅ 13 API endpointів
- ✅ Redis session + rate limiting
- ✅ AI module (7 задач, 3 провайдери, OCR)
- ✅ ARQ worker з реальним AI pipeline
- ✅ Фронтенд (login + dashboard)

---

## 📋 Що залишилось:

- **Step 5** — Stripe білінг
- **Step 6** — Фронтенд: design system, shared components
- **Step 7** — Фронтенд: wizard сторінки + result page
