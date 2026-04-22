import { cn } from "@/lib/utils";

const STEPS = ["Upload", "Job", "Optimize", "Export"];

interface WizardStepsProps {
  current: 0 | 1 | 2 | 3; // index
}

export function WizardSteps({ current }: WizardStepsProps) {
  return (
    <div className="mb-8 flex items-center gap-2">
      {STEPS.map((label, i) => (
        <div key={label} className="flex items-center gap-2">
          <div className="flex items-center gap-1.5">
            <div
              className={cn(
                "flex h-6 w-6 items-center justify-center rounded-full text-xs font-medium transition-all duration-150",
                i < current
                  ? "bg-accent text-white"
                  : i === current
                    ? "border-2 border-accent bg-accent/10 text-accent"
                    : "border border-bg-border bg-bg-surface text-text-muted",
              )}
            >
              {i < current ? "✓" : i + 1}
            </div>
            <span
              className={cn(
                "text-xs font-medium",
                i <= current ? "text-text-primary" : "text-text-muted",
              )}
            >
              {label}
            </span>
          </div>
          {i < STEPS.length - 1 && (
            <div
              className={cn(
                "h-px w-8 transition-all duration-150",
                i < current ? "bg-accent" : "bg-bg-border",
              )}
            />
          )}
        </div>
      ))}
    </div>
  );
}
