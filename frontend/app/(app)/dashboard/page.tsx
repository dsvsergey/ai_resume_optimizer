import { getServerSession } from "next-auth";
import { authOptions } from "@/lib/auth";
import { Button } from "@/components/ui/Button";
import Link from "next/link";
import type { Session } from "next-auth";

export default async function DashboardPage() {
  const session = (await getServerSession(authOptions)) as Session | null;
  const userName = session?.user?.name || "there";

  return (
    <div className="mx-auto max-w-5xl animate-fade-in">
      {/* Greeting */}
      <h1 className="mb-6 text-2xl font-bold text-text-primary">
        Good morning, {userName} 👋
      </h1>

      {/* Hero Card */}
      <div className="mb-8 rounded-2xl border border-accent/20 bg-accent/5 p-8">
        <h2 className="mb-2 text-xl font-semibold text-text-primary">
          Start new analysis
        </h2>
        <p className="mb-6 text-text-secondary">
          Upload your resume and paste a job description to get an
          AI-optimized version.
        </p>
        <Link href="/resume/upload">
          <Button variant="primary" size="lg">
            Upload resume
          </Button>
        </Link>
      </div>

      {/* Recent analyses */}
      <div>
        <h3 className="mb-4 text-lg font-semibold text-text-primary">
          Recent analyses
        </h3>

        {/* Empty state */}
        <div className="flex flex-col items-center justify-center rounded-2xl border border-bg-border bg-bg-surface py-16 text-center">
          <svg
            className="mb-4 h-12 w-12 text-text-muted"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={1.5}
              d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
            />
          </svg>
          <p className="text-text-secondary">
            No analyses yet. Upload your resume to start.
          </p>
        </div>
      </div>
    </div>
  );
}
