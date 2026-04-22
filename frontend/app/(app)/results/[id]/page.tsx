"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useSession } from "next-auth/react";
import { ArrowLeft, Download, CheckCircle, ChevronDown, ChevronUp } from "lucide-react";
import Link from "next/link";
import { toast } from "sonner";
import { api, type Result, ApiError } from "@/lib/api";
import { MatchScore } from "@/components/ui/MatchScore";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { ResultComparison } from "@/components/result/ResultComparison";
import { PremiumBlock } from "@/components/result/PremiumBlock";
import { WizardSteps } from "@/components/shared/WizardSteps";

interface Params {
  params: { id: string };
}

function SkeletonBlock({ className }: { className?: string }) {
  return (
    <div className={`animate-pulse rounded-xl bg-bg-surface ${className ?? "h-24 w-full"}`} />
  );
}

function AccordionItem({ q, a }: { q: string; a: string }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="border-b border-bg-border last:border-0">
      <button
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between py-4 text-left text-sm font-medium text-text-primary hover:text-accent"
      >
        {q}
        {open ? (
          <ChevronUp className="h-4 w-4 shrink-0 text-text-muted" />
        ) : (
          <ChevronDown className="h-4 w-4 shrink-0 text-text-muted" />
        )}
      </button>
      {open && (
        <p className="pb-4 text-sm leading-relaxed text-text-secondary">{a}</p>
      )}
    </div>
  );
}

export default function ResultPage({ params }: Params) {
  const router = useRouter();
  const { data: session } = useSession();
  const [result, setResult] = useState<Result | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!session) return;
    api
      .getTaskResult(params.id, session)
      .then(setResult)
      .catch((err) => {
        toast.error(err instanceof ApiError ? err.message : "Failed to load result");
      })
      .finally(() => setLoading(false));
  }, [params.id, session]);

  const isPaid = !result?.upgrade_required;
  const originalText = "Original resume content";
  const optimizedText =
    isPaid && result?.full_content
      ? result.full_content
      : result?.preview_content ?? "";

  if (loading) {
    return (
      <div className="mx-auto max-w-4xl animate-fade-in space-y-6">
        <WizardSteps current={3} />
        <SkeletonBlock className="h-10 w-64" />
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
          <SkeletonBlock className="h-48" />
          <SkeletonBlock className="h-48" />
        </div>
        <SkeletonBlock className="h-64" />
      </div>
    );
  }

  if (!result) return null;

  return (
    <div className="mx-auto max-w-4xl animate-fade-in">
      <WizardSteps current={3} />

      {/* Header */}
      <div className="mb-6 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Link
            href="/dashboard"
            className="flex h-8 w-8 items-center justify-center rounded-lg text-text-secondary hover:bg-bg-hover hover:text-text-primary"
          >
            <ArrowLeft className="h-4 w-4" />
          </Link>
          <h1 className="text-xl font-bold text-text-primary">Analysis Results</h1>
        </div>
        <Link href={`/results/${params.id}/export`}>
          <Button variant="secondary" size="sm">
            <Download className="mr-1.5 h-4 w-4" />
            Export PDF
          </Button>
        </Link>
      </div>

      {/* Score + Skills row */}
      <div className="mb-6 grid grid-cols-1 gap-6 md:grid-cols-2">
        {/* Match score + improvements */}
        <Card padding="lg">
          <div className="flex items-start gap-6">
            <MatchScore value={result.match_score ?? 0} />
            <div className="flex-1">
              <h3 className="mb-3 text-sm font-semibold uppercase tracking-wider text-text-muted">
                Improvements
              </h3>
              <ul className="space-y-2">
                {result.improvements.map((item, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-text-primary">
                    <CheckCircle className="mt-0.5 h-4 w-4 shrink-0 text-success" />
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </Card>

        {/* Missing skills */}
        <Card padding="lg">
          <h3 className="mb-3 text-sm font-semibold uppercase tracking-wider text-text-muted">
            Missing Skills
          </h3>
          {result.missing_skills.length === 0 ? (
            <p className="text-sm text-text-secondary">No critical gaps detected.</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {result.missing_skills.map((skill) => (
                <Badge key={skill} variant="warning">
                  {skill}
                </Badge>
              ))}
            </div>
          )}
        </Card>
      </div>

      {/* Resume comparison */}
      <Card padding="lg" className="mb-6">
        <h3 className="mb-4 text-sm font-semibold uppercase tracking-wider text-text-muted">
          Resume Comparison
        </h3>
        {isPaid && result.full_content ? (
          <ResultComparison original={originalText} optimized={optimizedText} />
        ) : (
          <PremiumBlock feature="full_resume" onUpgrade={() => router.push("/billing")}>
            <ResultComparison original={originalText} optimized={result.preview_content ?? ""} />
          </PremiumBlock>
        )}
      </Card>

      {/* Cover letter */}
      <Card padding="lg" className="mb-6">
        <h3 className="mb-4 text-sm font-semibold uppercase tracking-wider text-text-muted">
          Cover Letter
        </h3>
        {isPaid && result.cover_letter ? (
          <p className="whitespace-pre-wrap text-sm leading-relaxed text-text-primary">
            {result.cover_letter}
          </p>
        ) : (
          <PremiumBlock feature="cover_letter" onUpgrade={() => router.push("/billing")}>
            <p className="text-sm text-text-secondary">
              A tailored cover letter will appear here…
            </p>
          </PremiumBlock>
        )}
      </Card>

      {/* Interview Q&A */}
      <Card padding="lg">
        <h3 className="mb-4 text-sm font-semibold uppercase tracking-wider text-text-muted">
          Interview Q&amp;A
        </h3>
        {isPaid && result.interview_qa.length > 0 ? (
          <div>
            {result.interview_qa.map((item, i) => (
              <AccordionItem key={i} q={item.q} a={item.a} />
            ))}
          </div>
        ) : (
          <PremiumBlock feature="interview_prep" onUpgrade={() => router.push("/billing")}>
            <div className="space-y-3">
              {[1, 2, 3].map((n) => (
                <div key={n} className="h-10 rounded-lg bg-bg-border" />
              ))}
            </div>
          </PremiumBlock>
        )}
      </Card>
    </div>
  );
}
