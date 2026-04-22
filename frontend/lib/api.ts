import type { Session } from "next-auth";

const API_BASE =
  process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";

// ---------------------------------------------------------------------------
// Domain types
// ---------------------------------------------------------------------------

export interface Resume {
  id: string;
  title: string;
  file_url: string | null;
  file_hash: string | null;
  parsed_data: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface Job {
  id: string;
  company_name: string | null;
  job_text: string;
  job_text_hash: string;
  requirements: Record<string, unknown> | null;
  created_at: string;
}

export interface TaskStatus {
  task_id: string;
  status: "pending" | "processing" | "completed" | "failed";
  result_id: string | null;
  error: string | null;
}

export interface Result {
  result_id: string;
  match_score: number | null;
  missing_skills: string[];
  improvements: string[];
  preview_content: string | null;
  full_content: string | null;
  cover_letter: string | null;
  interview_qa: Array<{ q: string; a: string }>;
  upgrade_required?: boolean;
}

export interface BillingStatus {
  plan: "FREE" | "PAID";
  daily_requests_used: number;
  daily_requests_limit: number | null;
  subscription: {
    status: string;
    current_period_end: string | null;
  } | null;
}

export interface OptimizeRequest {
  resume_id: string;
  job_id: string;
  session_id: string;
}

export interface OptimizeResponse {
  task_id: string;
  result_id: string;
  cached: boolean;
}

export interface JobCreate {
  job_text: string;
  company_name?: string;
}

export interface CheckoutUrls {
  success_url: string;
  cancel_url: string;
}

// ---------------------------------------------------------------------------
// Error classes
// ---------------------------------------------------------------------------

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export class UpgradeRequiredError extends Error {
  constructor(public readonly feature: string) {
    super("Upgrade required");
    this.name = "UpgradeRequiredError";
  }
}

// ---------------------------------------------------------------------------
// Core fetch helper
// ---------------------------------------------------------------------------

async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {},
  session?: Session | null,
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };

  if (session?.accessToken) {
    headers["Authorization"] = `Bearer ${session.accessToken}`;
  }

  const res = await fetch(`${API_BASE}/api/v1${endpoint}`, {
    ...options,
    headers,
  });

  if (res.status === 402) {
    const data = await res.json().catch(() => ({}));
    throw new UpgradeRequiredError(data?.detail?.feature ?? "unknown");
  }

  if (!res.ok) {
    const error = await res
      .json()
      .catch(() => ({ detail: "Unknown error" }));
    throw new ApiError(
      res.status,
      typeof error.detail === "string"
        ? error.detail
        : JSON.stringify(error.detail),
    );
  }

  // 204 No Content
  if (res.status === 204) return undefined as unknown as T;

  return res.json() as Promise<T>;
}

// ---------------------------------------------------------------------------
// Multipart helper (for file uploads — no Content-Type so browser sets boundary)
// ---------------------------------------------------------------------------

async function apiUpload<T>(
  endpoint: string,
  formData: FormData,
  session?: Session | null,
): Promise<T> {
  const headers: Record<string, string> = {};

  if (session?.accessToken) {
    headers["Authorization"] = `Bearer ${session.accessToken}`;
  }

  const res = await fetch(`${API_BASE}/api/v1${endpoint}`, {
    method: "POST",
    headers,
    body: formData,
  });

  if (res.status === 402) {
    const data = await res.json().catch(() => ({}));
    throw new UpgradeRequiredError(data?.detail?.feature ?? "unknown");
  }

  if (!res.ok) {
    const error = await res
      .json()
      .catch(() => ({ detail: "Unknown error" }));
    throw new ApiError(
      res.status,
      typeof error.detail === "string"
        ? error.detail
        : JSON.stringify(error.detail),
    );
  }

  return res.json() as Promise<T>;
}

// ---------------------------------------------------------------------------
// Typed API surface
// ---------------------------------------------------------------------------

export const api = {
  // --- Resume ---

  uploadResumeFile: (
    file: File,
    title: string | undefined,
    session: Session,
  ) => {
    const form = new FormData();
    form.append("file", file);
    if (title) form.append("title", title);
    return apiUpload<{ resume_id: string; session_id: string; parsed_data: unknown }>(
      "/resumes/upload",
      form,
      session,
    );
  },

  uploadResumeText: (
    text: string,
    title: string | undefined,
    session: Session,
  ) => {
    const form = new FormData();
    form.append("text", text);
    if (title) form.append("title", title);
    return apiUpload<{ resume_id: string; session_id: string; parsed_data: unknown }>(
      "/resumes/upload",
      form,
      session,
    );
  },

  getResumes: (session: Session) =>
    apiRequest<Resume[]>("/resumes", {}, session),

  getResume: (id: string, session: Session) =>
    apiRequest<Resume>(`/resumes/${id}`, {}, session),

  // --- Job ---

  createJob: (data: JobCreate, sessionId: string | undefined, session: Session) =>
    apiRequest<{ job_id: string; job_text_hash: string }>(
      `/jobs${sessionId ? `?session_id=${sessionId}` : ""}`,
      { method: "POST", body: JSON.stringify(data) },
      session,
    ),

  getJob: (id: string, session: Session) =>
    apiRequest<Job>(`/jobs/${id}`, {}, session),

  // --- Optimize ---

  optimizeResume: (data: OptimizeRequest, session: Session) =>
    apiRequest<OptimizeResponse>(
      "/optimize",
      { method: "POST", body: JSON.stringify(data) },
      session,
    ),

  // --- Tasks ---

  getTaskStatus: (taskId: string, session: Session) =>
    apiRequest<TaskStatus>(`/tasks/${taskId}/status`, {}, session),

  getTaskResult: (taskId: string, session: Session) =>
    apiRequest<Result>(`/tasks/${taskId}/result`, {}, session),

  // --- Billing ---

  getBillingStatus: (session: Session) =>
    apiRequest<BillingStatus>("/billing/status", {}, session),

  createCheckout: (urls: CheckoutUrls, session: Session) =>
    apiRequest<{ checkout_url: string }>(
      "/billing/checkout",
      { method: "POST", body: JSON.stringify(urls) },
      session,
    ),

  createPortal: (return_url: string, session: Session) =>
    apiRequest<{ portal_url: string }>(
      "/billing/portal",
      { method: "POST", body: JSON.stringify({ return_url }) },
      session,
    ),
};
