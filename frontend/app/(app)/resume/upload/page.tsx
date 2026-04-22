"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useSession } from "next-auth/react";
import { toast } from "sonner";
import { UploadZone } from "@/components/resume/UploadZone";
import { Button } from "@/components/ui/Button";
import { WizardSteps } from "@/components/shared/WizardSteps";
import { api, ApiError } from "@/lib/api";
import { cn } from "@/lib/utils";

type Tab = "file" | "text";
type Step = "upload" | "parsing" | "done";

export default function UploadPage() {
  const router = useRouter();
  const { data: session } = useSession();

  const [tab, setTab] = useState<Tab>("file");
  const [step, setStep] = useState<Step>("upload");
  const [text, setText] = useState("");
  const [uploading, setUploading] = useState(false);

  async function handleFileUpload(file: File) {
    if (!session) return;
    setUploading(true);
    setStep("parsing");
    try {
      const result = await api.uploadResumeFile(file, undefined, session);
      localStorage.setItem("resume_id", result.resume_id);
      localStorage.setItem("session_id", result.session_id);
      setStep("done");
      router.push("/job");
    } catch (err) {
      setStep("upload");
      toast.error(err instanceof ApiError ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  }

  async function handleTextSubmit() {
    if (!session || !text.trim()) return;
    setUploading(true);
    setStep("parsing");
    try {
      const result = await api.uploadResumeText(text, undefined, session);
      localStorage.setItem("resume_id", result.resume_id);
      localStorage.setItem("session_id", result.session_id);
      setStep("done");
      router.push("/job");
    } catch (err) {
      setStep("upload");
      toast.error(err instanceof ApiError ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl animate-fade-in">
      <WizardSteps current={0} />

      <h1 className="mb-2 text-2xl font-bold text-text-primary">Upload Resume</h1>
      <p className="mb-8 text-text-secondary">
        Upload a PDF/DOCX file or paste your resume text.
      </p>

      {/* Tabs */}
      <div className="mb-6 flex rounded-xl border border-bg-border bg-bg-surface p-1">
        {(["file", "text"] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={cn(
              "flex-1 rounded-lg py-2 text-sm font-medium capitalize transition-all duration-150",
              tab === t
                ? "bg-accent/10 text-accent"
                : "text-text-secondary hover:text-text-primary",
            )}
          >
            {t === "file" ? "Upload file" : "Enter text"}
          </button>
        ))}
      </div>

      {tab === "file" ? (
        <UploadZone onUpload={handleFileUpload} loading={uploading} progress={uploading ? 60 : 0} />
      ) : (
        <div className="space-y-4">
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Paste your resume text here…"
            className="w-full resize-y rounded-xl border border-bg-border bg-bg-surface p-4 text-sm text-text-primary placeholder:text-text-muted focus:border-accent/60 focus:outline-none"
            style={{ minHeight: 300 }}
          />
          <Button
            variant="primary"
            onClick={handleTextSubmit}
            loading={uploading}
            disabled={!text.trim() || uploading}
          >
            Continue
          </Button>
        </div>
      )}
    </div>
  );
}
