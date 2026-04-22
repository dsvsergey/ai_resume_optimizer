"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useSession } from "next-auth/react";
import { toast } from "sonner";
import { Button } from "@/components/ui/Button";
import { WizardSteps } from "@/components/shared/WizardSteps";
import { api, ApiError } from "@/lib/api";

const MAX_CHARS = 5000;

export default function JobPage() {
  const router = useRouter();
  const { data: session } = useSession();

  const [jobText, setJobText] = useState("");
  const [company, setCompany] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!localStorage.getItem("session_id")) {
      router.replace("/resume/upload");
    }
  }, [router]);

  async function handleSubmit() {
    if (!session || !jobText.trim()) return;

    const sessionId = localStorage.getItem("session_id") ?? undefined;
    const resumeId = localStorage.getItem("resume_id");
    if (!resumeId) {
      toast.error("Resume not found, please upload again.");
      router.push("/resume/upload");
      return;
    }

    setLoading(true);
    try {
      const { job_id } = await api.createJob(
        { job_text: jobText, company_name: company || undefined },
        sessionId,
        session,
      );

      const { task_id } = await api.optimizeResume(
        { resume_id: resumeId, job_id, session_id: sessionId ?? "" },
        session,
      );

      router.push(`/optimize/${task_id}`);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Failed to start analysis");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl animate-fade-in">
      <WizardSteps current={1} />

      <h1 className="mb-2 text-2xl font-bold text-text-primary">Job Description</h1>
      <p className="mb-8 text-text-secondary">
        Paste the job posting you want to match your resume against.
      </p>

      <div className="space-y-5">
        <div>
          <label className="mb-2 block text-sm font-medium text-text-primary">
            Job description <span className="text-danger">*</span>
          </label>
          <textarea
            value={jobText}
            onChange={(e) => setJobText(e.target.value.slice(0, MAX_CHARS))}
            placeholder="We are looking for a Senior Software Engineer with experience in React, Node.js…"
            className="w-full resize-y rounded-xl border border-bg-border bg-bg-surface p-4 text-sm text-text-primary placeholder:text-text-muted focus:border-accent/60 focus:outline-none"
            style={{ minHeight: 200 }}
          />
          <p className="mt-1 text-right text-xs text-text-muted">
            {jobText.length} / {MAX_CHARS} chars
          </p>
        </div>

        <div>
          <label className="mb-2 block text-sm font-medium text-text-primary">
            Company name{" "}
            <span className="text-text-muted">(optional)</span>
          </label>
          <input
            type="text"
            value={company}
            onChange={(e) => setCompany(e.target.value)}
            placeholder="Acme Corp"
            className="w-full rounded-xl border border-bg-border bg-bg-surface px-4 py-3 text-sm text-text-primary placeholder:text-text-muted focus:border-accent/60 focus:outline-none"
          />
        </div>

        <Button
          variant="primary"
          onClick={handleSubmit}
          loading={loading}
          disabled={!jobText.trim() || loading}
        >
          Analyze job
        </Button>
      </div>
    </div>
  );
}
