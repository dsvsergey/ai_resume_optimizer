"use client";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";

const FEATURE_COPY: Record<
  "cover_letter" | "interview_prep" | "full_resume",
  string
> = {
  cover_letter: "Unlock your personalized cover letter",
  interview_prep: "Prepare for your interview with AI-generated Q&A",
  full_resume: "Get your fully optimized resume",
};

interface PremiumBlockProps {
  feature: "cover_letter" | "interview_prep" | "full_resume";
  children: React.ReactNode;
  onUpgrade: () => void;
}

export function PremiumBlock({ feature, children, onUpgrade }: PremiumBlockProps) {
  return (
    <div className="relative overflow-hidden rounded-2xl">
      {/* Blurred preview */}
      <div className="pointer-events-none select-none opacity-60 blur-sm">
        {children}
      </div>

      {/* Upgrade overlay */}
      <div className="absolute inset-0 flex flex-col items-center justify-center gap-4 rounded-2xl bg-bg/80 backdrop-blur-sm">
        <Badge variant="premium">Premium</Badge>
        <p className="max-w-xs text-center text-sm font-medium text-text-primary">
          {FEATURE_COPY[feature]}
        </p>
        <Button variant="primary" onClick={onUpgrade}>
          Unlock full optimization — $19/mo
        </Button>
      </div>
    </div>
  );
}
