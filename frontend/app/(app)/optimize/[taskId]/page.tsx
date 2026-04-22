"use client";

import { useCallback, useState } from "react";
import { useRouter } from "next/navigation";
import { TaskPoller } from "@/components/shared/TaskPoller";
import { WizardSteps } from "@/components/shared/WizardSteps";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";

interface Params {
  params: { taskId: string };
}

export default function OptimizePage({ params }: Params) {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);

  const handleComplete = useCallback(
    (resultId: string) => {
      router.push(`/results/${resultId}`);
    },
    [router],
  );

  const handleError = useCallback((err: string) => {
    setError(err);
  }, []);

  return (
    <div className="mx-auto max-w-xl animate-fade-in">
      <WizardSteps current={2} />

      <div className="flex min-h-[50vh] flex-col items-center justify-center gap-8">
        {/* Animated spinner */}
        <svg
          className="h-12 w-12 animate-spin text-accent"
          viewBox="0 0 24 24"
          fill="none"
        >
          <circle
            className="opacity-25"
            cx="12"
            cy="12"
            r="10"
            stroke="currentColor"
            strokeWidth="2"
          />
          <path
            className="opacity-75"
            fill="currentColor"
            d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
          />
        </svg>

        {error ? (
          <Card padding="md" className="w-full text-center">
            <p className="mb-4 text-sm text-danger">{error}</p>
            <Button variant="secondary" onClick={() => router.push("/job")}>
              Go back
            </Button>
          </Card>
        ) : (
          <div className="w-full max-w-sm">
            <TaskPoller
              taskId={params.taskId}
              onComplete={handleComplete}
              onError={handleError}
            />
          </div>
        )}
      </div>
    </div>
  );
}
