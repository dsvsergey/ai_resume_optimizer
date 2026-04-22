"use client";

import { useSession } from "next-auth/react";
import { ArrowLeft, FileText, FileDown } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { PremiumBlock } from "@/components/result/PremiumBlock";
import { WizardSteps } from "@/components/shared/WizardSteps";

interface Params {
  params: { id: string };
}

const API_BASE =
  process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";

export default function ExportPage({ params }: Params) {
  const { data: session } = useSession();
  const router = useRouter();

  // Determine plan from session (requires plan field on NextAuth user)
  const isPaid = (session?.user as { plan?: string })?.plan === "PAID";

  function downloadUrl(format: "pdf" | "docx") {
    return `${API_BASE}/api/v1/results/${params.id}/export?format=${format}`;
  }

  async function handleDownload(format: "pdf" | "docx") {
    if (!session?.accessToken) {
      toast.error("Session expired, please log in again.");
      return;
    }
    try {
      const res = await fetch(downloadUrl(format), {
        headers: { Authorization: `Bearer ${session.accessToken}` },
      });
      if (!res.ok) throw new Error("Export failed");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `resume-optimized.${format}`;
      a.click();
      URL.revokeObjectURL(url);
      toast.success("Download started");
    } catch {
      toast.error("Export failed. Please try again.");
    }
  }

  const exportCards = (
    <div className="grid gap-4 sm:grid-cols-2">
      <Card padding="md" hover>
        <div className="flex items-start gap-4">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-danger/10">
            <FileText className="h-5 w-5 text-danger" />
          </div>
          <div className="flex-1">
            <p className="font-medium text-text-primary">PDF</p>
            <p className="mt-0.5 text-xs text-text-secondary">
              Best for sending to recruiters
            </p>
          </div>
        </div>
        <Button
          variant="primary"
          className="mt-4 w-full"
          onClick={() => handleDownload("pdf")}
          disabled={!isPaid}
        >
          <FileDown className="mr-1.5 h-4 w-4" />
          Download PDF
        </Button>
      </Card>

      <Card padding="md" hover>
        <div className="flex items-start gap-4">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent/10">
            <FileText className="h-5 w-5 text-accent" />
          </div>
          <div className="flex-1">
            <p className="font-medium text-text-primary">Word (DOCX)</p>
            <p className="mt-0.5 text-xs text-text-secondary">
              Editable in Microsoft Word
            </p>
          </div>
        </div>
        <Button
          variant="secondary"
          className="mt-4 w-full"
          onClick={() => handleDownload("docx")}
          disabled={!isPaid}
        >
          <FileDown className="mr-1.5 h-4 w-4" />
          Download DOCX
        </Button>
      </Card>
    </div>
  );

  return (
    <div className="mx-auto max-w-2xl animate-fade-in">
      <WizardSteps current={3} />

      <div className="mb-6 flex items-center gap-3">
        <Link
          href={`/results/${params.id}`}
          className="flex h-8 w-8 items-center justify-center rounded-lg text-text-secondary hover:bg-bg-hover hover:text-text-primary"
        >
          <ArrowLeft className="h-4 w-4" />
        </Link>
        <h1 className="text-xl font-bold text-text-primary">Export Resume</h1>
      </div>

      {isPaid ? (
        exportCards
      ) : (
        <PremiumBlock feature="full_resume" onUpgrade={() => router.push("/billing")}>
          {exportCards}
        </PremiumBlock>
      )}

      <div className="mt-8 text-center">
        <Link href="/dashboard">
          <Button variant="ghost">Start new analysis</Button>
        </Link>
      </div>
    </div>
  );
}
