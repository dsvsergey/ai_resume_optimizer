import Link from "next/link";
import { FileText } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import type { Resume } from "@/lib/api";

interface ResumeCardProps {
  resume: Resume;
  matchScore?: number | null;
  resultId?: string | null;
}

function scoreVariant(score: number): "success" | "warning" | "danger" {
  if (score >= 70) return "success";
  if (score >= 40) return "warning";
  return "danger";
}

export function ResumeCard({ resume, matchScore, resultId }: ResumeCardProps) {
  const date = new Date(resume.created_at).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });

  return (
    <div className="flex items-center justify-between rounded-2xl border border-bg-border bg-bg-surface p-4 transition-all duration-150 hover:border-accent/40">
      <div className="flex min-w-0 items-center gap-3">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-accent/10">
          <FileText className="h-4 w-4 text-accent" />
        </div>
        <div className="min-w-0">
          <p className="truncate text-sm font-medium text-text-primary">
            {resume.title}
          </p>
          <p className="text-xs text-text-secondary">{date}</p>
        </div>
      </div>

      <div className="ml-4 flex shrink-0 items-center gap-3">
        {matchScore != null && (
          <Badge variant={scoreVariant(matchScore)}>{matchScore}% match</Badge>
        )}
        {resultId ? (
          <Link href={`/results/${resultId}`}>
            <Button variant="ghost" size="sm">
              View
            </Button>
          </Link>
        ) : (
          <Link href="/resume/upload">
            <Button variant="ghost" size="sm">
              Analyze
            </Button>
          </Link>
        )}
      </div>
    </div>
  );
}
