"use client";

import { useEffect, useState } from "react";
import { CheckCircle, XCircle } from "lucide-react";
import { useTaskStatus } from "@/lib/hooks/useTaskStatus";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { Button } from "@/components/ui/Button";

const PROCESSING_STEPS = [
  "Parsing job description…",
  "Matching your skills…",
  "Rewriting your resume…",
  "Generating improvements…",
];

interface TaskPollerProps {
  taskId: string;
  onComplete: (resultId: string) => void;
  onError: (error: string) => void;
}

export function TaskPoller({ taskId, onComplete, onError }: TaskPollerProps) {
  const { data } = useTaskStatus(taskId);
  const [stepIndex, setStepIndex] = useState(0);

  useEffect(() => {
    if (data?.status !== "processing") return;
    const interval = setInterval(() => {
      setStepIndex((i) => (i + 1) % PROCESSING_STEPS.length);
    }, 3000);
    return () => clearInterval(interval);
  }, [data?.status]);

  useEffect(() => {
    if (data?.status === "completed" && data.result_id) {
      onComplete(data.result_id);
    }
    if (data?.status === "failed" && data.error) {
      onError(data.error);
    }
  }, [data?.status, data?.result_id, data?.error, onComplete, onError]);

  if (!data || data.status === "pending") {
    return (
      <div className="space-y-3 text-center">
        <p className="text-sm text-text-secondary">Queued…</p>
        <ProgressBar value={10} animated />
      </div>
    );
  }

  if (data.status === "processing") {
    return (
      <div className="space-y-3 text-center">
        <p className="text-sm font-medium text-text-primary animate-fade-in">
          {PROCESSING_STEPS[stepIndex]}
        </p>
        <ProgressBar value={40 + stepIndex * 15} animated />
      </div>
    );
  }

  if (data.status === "completed") {
    return (
      <div className="flex items-center gap-2 text-success">
        <CheckCircle className="h-5 w-5" />
        <span className="text-sm font-medium">Done!</span>
      </div>
    );
  }

  return (
    <div className="flex flex-col items-center gap-3 text-danger">
      <XCircle className="h-8 w-8" />
      <p className="text-sm">{data.error ?? "Something went wrong"}</p>
    </div>
  );
}
