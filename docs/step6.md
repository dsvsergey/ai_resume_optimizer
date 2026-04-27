# Step 6 — Frontend: Фундамент, Design System, Layout

## Роль
Ти — Senior Frontend Engineer + UI/UX Designer.
Реалізуєш Next.js 14 App Router додаток для "AI Resume Optimizer".
Стиль: Minimalistic dark UI у дусі Linear / Stripe / Notion.

## Передумова
- Step 1 виконано: NextAuth конфіг, login сторінка, middleware існують

---

## Завдання цього кроку

1. Налаштувати Design System (Tailwind tokens)
2. Реалізувати Sidebar layout
3. Реалізувати всі shared компоненти
4. Реалізувати Dashboard сторінку
5. Додати API client (`lib/api.ts`)

---

## Design System

### `tailwind.config.ts`

```ts
import type { Config } from 'tailwindcss'

const config: Config = {
  darkMode: 'class',
  content: ['./app/**/*.{ts,tsx}', './components/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        bg: {
          DEFAULT:  '#0f0f0f',
          surface:  '#1a1a1a',
          border:   '#2a2a2a',
          hover:    '#222222',
        },
        text: {
          primary:   '#f0f0f0',
          secondary: '#888888',
          muted:     '#555555',
        },
        accent: {
          DEFAULT: '#6366f1',   // indigo-500
          hover:   '#4f46e5',   // indigo-600
          subtle:  '#6366f120', // 12% opacity
        },
        success: '#22c55e',
        warning: '#f59e0b',
        danger:  '#ef4444',
      },
      borderRadius: {
        xl:   '12px',
        '2xl':'16px',
        full: '9999px',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'fade-in':    'fadeIn 0.2s ease-out',
        'slide-up':   'slideUp 0.3s ease-out',
      },
      keyframes: {
        fadeIn:  { from: { opacity: '0' }, to: { opacity: '1' } },
        slideUp: { from: { opacity: '0', transform: 'translateY(8px)' },
                   to:   { opacity: '1', transform: 'translateY(0)' } },
      },
    },
  },
  plugins: [],
}

export default config
```

### `app/globals.css`
```css
@tailwind base;
@tailwind components;
@tailwind utilities;

html { color-scheme: dark; }
body {
  background-color: #0f0f0f;
  color: #f0f0f0;
  font-family: 'Inter', system-ui, sans-serif;
}

/* Custom scrollbar */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #1a1a1a; }
::-webkit-scrollbar-thumb { background: #2a2a2a; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #3a3a3a; }
```

---

## Shared компоненти

### `components/ui/Button.tsx`
```tsx
interface ButtonProps {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger'
  size?: 'sm' | 'md' | 'lg'
  loading?: boolean
  disabled?: boolean
  children: React.ReactNode
  onClick?: () => void
  className?: string
}

// Стилі:
// primary:   bg-accent text-white hover:bg-accent-hover
// secondary: bg-bg-surface border border-bg-border text-text-primary hover:bg-bg-hover
// ghost:     text-text-secondary hover:text-text-primary hover:bg-bg-hover
// danger:    bg-danger/10 text-danger hover:bg-danger/20
//
// Loading: spinner замість тексту (animate-spin svg)
// Всі: transition-all duration-150 rounded-xl font-medium
```

### `components/ui/Card.tsx`
```tsx
interface CardProps {
  padding?: 'sm' | 'md' | 'lg'
  hover?: boolean
  children: React.ReactNode
  className?: string
}

// bg-bg-surface border border-bg-border rounded-2xl
// hover prop → hover:border-accent/40 hover:bg-bg-hover transition-all
// padding: sm=p-4, md=p-6, lg=p-8
```

### `components/ui/Badge.tsx`
```tsx
interface BadgeProps {
  variant?: 'default' | 'success' | 'warning' | 'danger' | 'premium'
  children: React.ReactNode
}

// default:  bg-bg-border text-text-secondary
// success:  bg-success/10 text-success
// warning:  bg-warning/10 text-warning
// danger:   bg-danger/10 text-danger
// premium:  bg-accent/10 text-accent border border-accent/30
// Спільне: text-xs font-medium px-2.5 py-1 rounded-full
```

### `components/ui/ProgressBar.tsx`
```tsx
interface ProgressBarProps {
  value: number       // 0–100
  label?: string
  animated?: boolean  // pulse animation під час processing
}

// Container: bg-bg-border rounded-full h-2
// Fill: bg-accent rounded-full transition-all duration-500
// animated=true: animate-pulse-slow на fill
// label: text-text-secondary text-sm mb-2
```

### `components/ui/MatchScore.tsx`
```tsx
interface MatchScoreProps {
  value: number  // 0–100
}

// >70  → color: success (#22c55e)
// 40–70 → color: warning (#f59e0b)
// <40  → color: danger  (#ef4444)
//
// Великий відсоток: text-5xl font-bold
// Текст під ним: "Match Score" text-text-secondary
// Опційно: кільцевий SVG прогрес навколо числа
```

---

## Layout

### `app/(app)/layout.tsx`
```tsx
// Server Component
// Перевірити сесію getServerSession() → redirect('/login') якщо немає
// Render: <div className="flex h-screen bg-bg">
//           <Sidebar />
//           <main className="flex-1 overflow-auto p-6">
//             {children}
//           </main>
//         </div>
```

### `components/layout/Sidebar.tsx`
```tsx
// Dark sidebar: bg-bg-surface border-r border-bg-border w-60 h-screen
// Фіксована, не скролиться

// Структура:
// ┌─────────────────────┐
// │  Logo: "ResumeAI"   │  ← text-text-primary font-bold + accent dot
// ├─────────────────────┤
// │  [icon] Dashboard   │  ← nav items
// │  [icon] My Resumes  │
// │  [icon] Jobs        │
// │  [icon] Results     │
// ├─────────────────────┤
// │  [icon] Billing     │  ← Badge: FREE або PRO
// │  [avatar] email     │  ← знизу
// └─────────────────────┘

// Активний пункт: bg-accent/10 text-accent border-l-2 border-accent
// Неактивний: text-text-secondary hover:text-text-primary hover:bg-bg-hover
// Використовувати usePathname() для визначення active

// Іконки: lucide-react (LayoutDashboard, FileText, Briefcase, BarChart2, CreditCard)

// Responsive:
// Desktop (≥1280px): повна ширина з текстом
// Tablet (768–1279px): w-16, тільки іконки (tooltip з назвою)
// Mobile (<768px): прихований, Bottom Navigation замість нього
```

### `components/layout/BottomNav.tsx` (mobile)
```tsx
// fixed bottom-0 left-0 right-0
// bg-bg-surface border-t border-bg-border
// 4 іконки: Dashboard, Resumes, Results, Billing
// Показувати тільки на mobile (md:hidden)
```

---

## `lib/api.ts` — API client

```ts
const API_BASE = process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:8000'

async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {},
  session?: Session | null,
): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  }

  if (session?.accessToken) {
    headers['Authorization'] = `Bearer ${session.accessToken}`
  }

  const res = await fetch(`${API_BASE}/api/v1${endpoint}`, {
    ...options,
    headers,
  })

  if (res.status === 402) {
    const data = await res.json()
    throw new UpgradeRequiredError(data.feature)
  }

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: 'Unknown error' }))
    throw new ApiError(res.status, error.detail)
  }

  return res.json()
}

// Typed helpers:
export const api = {
  // Resume
  uploadResume: (file: File, sessionToken: string) => ...,
  getResumes: (session: Session) => apiRequest<Resume[]>('/resumes', {}, session),

  // Job
  createJob: (data: JobCreate, session: Session) => ...,

  // Optimize
  optimizeResume: (data: OptimizeRequest, session: Session) => ...,

  // Tasks
  getTaskStatus: (taskId: string, session: Session) => ...,

  // Results
  getResult: (id: string, session: Session) => ...,

  // Billing
  getBillingStatus: (session: Session) => ...,
  createCheckout: (urls: CheckoutUrls, session: Session) => ...,
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message)
  }
}

export class UpgradeRequiredError extends Error {
  constructor(public feature: string) {
    super('Upgrade required')
  }
}
```

---

## `app/(app)/dashboard/page.tsx`

```tsx
// Server Component (з getServerSession)
// Layout:
//
// "Good morning, {name}" ← персоналізоване вітання
// ─────────────────────
// Hero Card (bg-accent/5 border-accent/20):
//   "Start new analysis"
//   "Upload your resume and paste a job description"
//   [Button primary] "Upload resume" → /resume/upload
//
// ─────────────────────
// "Recent analyses" (якщо є)
//   Grid 2 cols → ResumeCard компоненти
//
// "Recent analyses" (якщо немає)
//   Empty state: іконка + "No analyses yet. Upload your resume to start."

// ResumeCard:
//   bg-bg-surface border border-bg-border rounded-2xl p-4 hover:border-accent/40
//   Назва резюме | Дата | MatchScore badge | [Button ghost] "View"
```

---

## Результат кроку
- [ ] `tailwind.config.ts` з повним design system
- [ ] `globals.css` з dark mode базою
- [ ] 5 shared UI компонентів (Button, Card, Badge, ProgressBar, MatchScore)
- [ ] Sidebar (responsive: full / icon-only / hidden)
- [ ] BottomNav для mobile
- [ ] Protected layout `(app)/layout.tsx`
- [ ] Dashboard сторінка (hero + recent analyses)
- [ ] `lib/api.ts` typed API client

---

## Що НЕ реалізовувати на цьому кроці
- Wizard сторінки (upload, job, optimize) — Step 7
- Result page — Step 7
- Billing сторінка — Step 7
