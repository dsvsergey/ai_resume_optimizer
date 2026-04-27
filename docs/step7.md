# Step 7 — Frontend: Wizard сторінки та Result Page

## Роль
Ти — Senior Frontend Engineer. Реалізуєш основний user flow для "AI Resume Optimizer".
Next.js 14, TanStack Query, Tailwind з design tokens зі Step 6.

## Передумова
- Step 6 виконано: layout, sidebar, shared компоненти, `lib/api.ts` готові
- Design tokens доступні (кольори, borderRadius тощо)

---

## Завдання цього кроку

Реалізуй wizard flow та ключові сторінки:
1. Upload Resume `/resume/upload`
2. Job Input `/job`
3. Processing `/optimize/[taskId]`
4. **Result Page** `/results/[id]` ⭐ (головна, найскладніша)
5. Export `/results/[id]/export`
6. Billing `/billing`

---

## Компоненти для цього кроку

### `components/resume/UploadZone.tsx`
```tsx
interface UploadZoneProps {
  onUpload: (file: File) => void
  loading?: boolean
  progress?: number  // 0-100
}

// Drag & drop zone:
// border-2 border-dashed border-bg-border rounded-2xl p-12
// hover/drag-over: border-accent/60 bg-accent/5
// Центровано: іконка Upload (lucide) + "Drop your resume here"
// + "PDF or DOCX, max 10MB" text-text-muted
// Або кнопка "Choose file" (прихований <input type="file">)
//
// loading=true: ProgressBar з animated=true поверх зони
// Після вибору файлу: показати ім'я файлу + розмір
```

### `components/result/ResultComparison.tsx`
```tsx
interface ResultComparisonProps {
  original: string
  optimized: string
}

// Split view 50/50 на desktop:
// ┌─────────────────────┬──────────────────────┐
// │  Original resume    │  Optimized resume    │
// │  (read-only)        │  (highlighted diffs) │
// └─────────────────────┴──────────────────────┘
//
// Diff highlighting: порівняти по реченнях
//   додано → bg-success/10 text-success border-l-2 border-success
//   видалено → bg-danger/10 text-danger line-through opacity-60
//   без змін → text-text-primary
//
// На mobile: tabs "Original" / "Optimized" замість split
// Обидві панелі: overflow-y-auto max-h-96 custom scrollbar
// Шрифт: font-mono text-sm line-height relaxed
```

### `components/result/PremiumBlock.tsx`
```tsx
interface PremiumBlockProps {
  feature: 'cover_letter' | 'interview_prep' | 'full_resume'
  children: React.ReactNode  // blurred preview content
  onUpgrade: () => void
}

// Relative container:
// 1. Blurred content: blur-sm pointer-events-none select-none opacity-60
// 2. Overlay поверх:
//    absolute inset-0 flex flex-col items-center justify-center
//    bg-bg/80 backdrop-blur-sm rounded-2xl
//    Badge "Premium" (variant=premium)
//    Текст відповідно до feature:
//      cover_letter:   "Unlock your personalized cover letter"
//      interview_prep: "Prepare for your interview with AI-generated Q&A"
//      full_resume:    "Get your fully optimized resume"
//    Button primary "Unlock full optimization — $19/mo" onClick={onUpgrade}
```

### `components/shared/TaskPoller.tsx`
```tsx
interface TaskPollerProps {
  taskId: string
  onComplete: (resultId: string) => void
  onError: (error: string) => void
}

// useTaskStatus hook всередині
// Відображає статус + ProgressBar з анімацією
// Статус labels:
//   pending:    "Queued..."
//   processing: анімовані кроки (div що змінюються кожні 3с):
//               "Parsing job description..."
//               → "Matching your skills..."
//               → "Rewriting your resume..."
//               → "Generating improvements..."
//   completed: "Done! ✓" → одразу викликає onComplete(resultId)
//   failed: показати error + кнопка "Try again"
```

### `lib/hooks/useTaskStatus.ts`
```ts
import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { useSession } from 'next-auth/react'

export function useTaskStatus(taskId: string | null) {
  const { data: session } = useSession()

  return useQuery({
    queryKey: ['task', taskId],
    queryFn: () => api.getTaskStatus(taskId!, session),
    enabled: !!taskId && !!session,
    refetchInterval: (query) => {
      const status = query.state.data?.status
      return status === 'completed' || status === 'failed' ? false : 2000
    },
    staleTime: 0,
  })
}
```

---

## Сторінки

### `app/(app)/resume/upload/page.tsx`
```tsx
'use client'

// State: step ('upload' | 'parsing' | 'done')
// 1. step=upload: UploadZone або textarea "Enter manually"
//    Tabs: "Upload file" | "Enter text"
//    Upload file → UploadZone
//    Enter text → <textarea placeholder="Paste your resume text here..." />
//                 мінімальна висота 300px, resize-y
//
// 2. Після submit:
//    → POST /upload-resume (multipart або JSON)
//    → step=parsing, показати ProgressBar animated
//    → зберегти { resume_id, session_id } у localStorage
//
// 3. step=done:
//    → redirect('/job')
//
// Progress steps (вгорі): ● Upload → ○ Job → ○ Optimize → ○ Export
// (● = активний, ○ = неактивний)
```

### `app/(app)/job/page.tsx`
```tsx
'use client'

// Відновити session_id з localStorage
// Якщо немає → redirect('/resume/upload')

// Form:
//   Textarea "Paste job description here..."
//     мінімум 200px, resize-y, bg-bg-surface border-bg-border
//     placeholder показати приклад тексту вакансії
//   Input "Company name (optional)" — text input
//   Character counter: "X / 5000 chars"
//   Button "Analyze job" primary → POST /jobs
//     потім POST /optimize-resume → { task_id }
//     redirect /optimize/{task_id}
//
// Progress steps: ● Upload → ● Job → ○ Optimize → ○ Export
```

### `app/(app)/optimize/[taskId]/page.tsx`
```tsx
'use client'

// Повноекранний processing стан
// Центровано на сторінці:
//   Animated spinner (svg, 48px, accent color)
//   TaskPoller taskId={params.taskId}
//     onComplete={(resultId) => router.push(`/results/${resultId}`)}
//     onError={(error) => setError(error)}
//
// Якщо error: Card з текстом помилки + Button "Go back" → /job
//
// Progress steps: ● Upload → ● Job → ● Optimize → ○ Export
```

### `app/(app)/results/[id]/page.tsx` ⭐ ГОЛОВНА СТОРІНКА
```tsx
'use client'

// Завантажити result через api.getResult(id)
// Loading: skeleton placeholders

// Layout (desktop):
// ┌──────────────────────────────────────────────┐
// │  ← Back   "Analysis Results"   [Export PDF]  │
// ├───────────────────────┬──────────────────────┤
// │                       │                      │
// │  MatchScore (великий) │   Missing skills     │
// │                       │   [React][TypeScript]│
// │  Improvements list    │   (Badge для кожного)│
// │                       │                      │
// ├───────────────────────┴──────────────────────┤
// │  ResultComparison (split view)               │
// ├──────────────────────────────────────────────┤
// │  Cover Letter section                        │
// │  (PremiumBlock якщо FREE)                    │
// ├──────────────────────────────────────────────┤
// │  Interview Q&A section                       │
// │  (PremiumBlock якщо FREE)                    │
// └──────────────────────────────────────────────┘

// Логіка FREE vs PAID:
//   FREE: ResultComparison показує preview_content + blur на решті
//         PremiumBlock на cover_letter та interview_prep
//   PAID: все відкрито, full_content у ResultComparison

// Missing skills: кожен скіл як Badge variant=warning
// Improvements: нумерований список з іконкою CheckCircle (lucide)
// Interview Q&A (PAID):
//   Accordion: питання → клік → відповідь розкривається

// onUpgrade: router.push('/billing')

// Progress steps: ● Upload → ● Job → ● Optimize → ● Export
```

### `app/(app)/results/[id]/export/page.tsx`
```tsx
// Список форматів:
// Card "Download PDF"  [Button primary] → GET /results/{id}/export?format=pdf
// Card "Download DOCX" [Button secondary] → GET /results/{id}/export?format=docx
//
// Для FREE: кнопки задизейблені + PremiumBlock навколо
// Preview: iframe або @react-pdf/renderer preview

// Після download → Button "Start new analysis" → /dashboard
```

### `app/(app)/billing/page.tsx`
```tsx
// Завантажити GET /billing/status
//
// FREE план:
//   Card з описом плану
//   "3 analyses per day · Basic matching · Resume parsing"
//   Button primary "Upgrade to Pro — $19/mo"
//     → POST /billing/checkout → redirect до Stripe
//   Usage meter: "X / 3 analyses used today"
//   ProgressBar value={(used/3)*100}
//
// PRO план:
//   Badge "PRO" variant=premium
//   "Renewal: {current_period_end}"
//   "Unlimited analyses · Full AI optimization · Cover letters · Interview prep"
//   Button ghost "Manage subscription" → POST /billing/portal → redirect до Stripe Portal
//
// Query params: ?success=1 → показати toast "Welcome to Pro! 🎉"
//               ?canceled=1 → показати toast "Checkout canceled"
```

---

## Providers Setup

### `app/(app)/layout.tsx` — додати QueryClient

```tsx
// Обгорнути children у:
// <QueryClientProvider client={queryClient}>
//   {children}
// </QueryClientProvider>
//
// QueryClient config:
//   defaultOptions.queries.retry = 1
//   defaultOptions.queries.staleTime = 30_000
```

---

## Responsive behavior

| Компонент | Mobile | Desktop |
|---|---|---|
| Sidebar | прихований | видимий |
| BottomNav | видима | прихована |
| ResultComparison | tabs (Original/Optimized) | split view 50/50 |
| MatchScore | вгорі сторінки | ліва колонка |
| PremiumBlock | висота auto | fixed aspect ratio |

---

## Анімації та UX деталі

- Всі transitions: `transition-all duration-150 ease-out`
- Hover на картках: `scale-[1.01]` (ледь помітно)
- Loading states: skeleton (animate-pulse bg-bg-surface) замість спінерів де можливо
- Toast notifications: використати `sonner` або `react-hot-toast`
  - success: зелений, 3с
  - error: червоний, 5с
  - promise toast для async операцій
- Сторінки: `animate-fade-in` при mount

---

## Результат кроку
- [ ] UploadZone компонент (drag & drop + textarea fallback)
- [ ] ResultComparison (split + diff highlighting + mobile tabs)
- [ ] PremiumBlock (blur overlay + CTA)
- [ ] TaskPoller (polling з анімованими статусами)
- [ ] `useTaskStatus` hook (TanStack Query)
- [ ] 6 сторінок: upload, job, optimize, results, export, billing
- [ ] QueryClientProvider у layout
- [ ] Responsive поведінка по всіх breakpoints
- [ ] Toast notifications

---

## Що НЕ реалізовувати на цьому кроці
- WebSocket (замість polling) — Roadmap
- LinkedIn import — Roadmap
- Resume version history — Roadmap
