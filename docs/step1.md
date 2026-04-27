# Step 1 — Фундамент проекту та автентифікація

## Роль
Ти — Senior Full-Stack Architect. Ініціалізуєш MVP "AI Resume Optimizer".
Стек: **Next.js 14 App Router** (фронт) + **FastAPI** (бек).

---

## Завдання цього кроку

Реалізуй повний шар автентифікації — єдиний, узгоджений між фронтом і беком.

---

## Архітектура auth (важливо — читай уважно)

```
[Next.js]  NextAuth.js (Google Provider)
              │
              │  після успішного Google OAuth →
              │  NextAuth викликає backend: POST /auth/google { id_token }
              ▼
[FastAPI]  POST /auth/google
              │  верифікує Google id_token через google-auth-oauthlib
              │  створює або знаходить User у PostgreSQL
              │  видає: access_token (JWT, 15хв) + refresh_token (JWT, 7д)
              ▼
[Next.js]  NextAuth зберігає { access_token, refresh_token } у JWT-сесії
           (httpOnly cookie через NextAuth — НЕ localStorage)
              │
              │  кожен API запит: Authorization: Bearer {access_token}
              ▼
[FastAPI]  auth middleware верифікує JWT на кожному захищеному роуті
```

---

## Backend — реалізуй

### 1. Структура (тільки цей крок)
```
backend/
├── app/
│   ├── core/
│   │   ├── config.py        # pydantic Settings (env vars)
│   │   ├── security.py      # JWT create/verify
│   │   └── database.py      # async SQLAlchemy engine + session
│   ├── models/
│   │   └── user.py          # User ORM model
│   ├── schemas/
│   │   └── auth.py          # GoogleAuthRequest, TokenResponse, UserOut
│   ├── api/v1/
│   │   └── auth.py          # POST /auth/google, POST /auth/refresh
│   └── main.py              # FastAPI app init + router include
├── migrations/              # Alembic init
├── .env.example
└── requirements.txt
```

### 2. `core/config.py`
```python
# Pydantic v2 Settings
# Поля: DATABASE_URL, REDIS_URL, SECRET_KEY, GOOGLE_CLIENT_ID,
#       GOOGLE_CLIENT_SECRET, ACCESS_TOKEN_EXPIRE_MINUTES=15,
#       REFRESH_TOKEN_EXPIRE_DAYS=7
```

### 3. `core/security.py`
```python
# create_access_token(data: dict) -> str
# create_refresh_token(data: dict) -> str
# verify_token(token: str) -> dict | None
# get_current_user(token: str = Depends(oauth2_scheme)) -> User
```

### 4. `models/user.py`
```python
# Поля: id (UUID), email, name, avatar_url, google_id,
#       plan (Enum: FREE/PAID), created_at, updated_at
```

### 5. `api/v1/auth.py`
```python
# POST /auth/google
#   body: { id_token: str }
#   → верифікувати через google.oauth2.id_token.verify_oauth2_token()
#   → upsert User
#   → повернути { access_token, refresh_token, user }

# POST /auth/refresh
#   body: { refresh_token: str }
#   → верифікувати refresh JWT
#   → повернути новий access_token
```

### 6. Auth middleware
```python
# Dependency: get_current_user — використовувати на всіх захищених роутах
# Повертати HTTP 401 при невалідному або відсутньому токені
```

---

## Frontend — реалізуй

### 1. Структура (тільки цей крок)
```
frontend/
├── app/
│   ├── (auth)/
│   │   └── login/
│   │       └── page.tsx     # сторінка логіну
│   ├── (app)/
│   │   └── layout.tsx       # protected layout (заглушка)
│   ├── api/
│   │   └── auth/
│   │       └── [...nextauth]/
│   │           └── route.ts # NextAuth handler
│   └── middleware.ts        # захист (app) routes
├── lib/
│   └── auth.ts              # NextAuth config
└── .env.local.example
```

### 2. `lib/auth.ts` — NextAuth config
```ts
// GoogleProvider
// callbacks.jwt: після signIn → POST до BACKEND_URL/auth/google з id_token
//   → зберегти { access_token, refresh_token, user } у JWT
// callbacks.session: прокинути user + access_token у session
// session.strategy: "jwt"
```

### 3. `middleware.ts`
```ts
// Захищати всі маршрути (app)/*
// Редирект на /login якщо немає сесії
// Використовувати withAuth від next-auth/middleware
```

### 4. `app/(auth)/login/page.tsx`
```tsx
// Dark mode (bg: #0f0f0f)
// Центрована картка з логотипом "ResumeAI"
// Кнопка "Continue with Google" → signIn('google')
// Tailwind + shadcn/ui Button
```

---

## ENV змінні (обидва сервіси)

**Backend `.env`:**
```
DATABASE_URL=postgresql+asyncpg://...
REDIS_URL=redis://localhost:6379
SECRET_KEY=...
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
```

**Frontend `.env.local`:**
```
NEXTAUTH_SECRET=...
NEXTAUTH_URL=http://localhost:3000
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
BACKEND_URL=http://localhost:8000
```

---

## Результат кроку
- [ ] `POST /auth/google` верифікує Google token і повертає JWT пару
- [ ] `POST /auth/refresh` оновлює access token
- [ ] NextAuth передає Google id_token на бекенд і зберігає JWT у сесії
- [ ] `/login` сторінка з Google OAuth кнопкою
- [ ] `middleware.ts` захищає всі `(app)/*` маршрути
- [ ] Alembic міграція для таблиці `users`

---

## Що НЕ реалізовувати на цьому кроці
- Resume upload, AI, billing — все це в наступних кроках
- Mock дані не потрібні — auth має бути реальним
