import { cn } from "@/lib/utils";

interface ProgressBarProps {
  value: number;        // 0–100
  label?: string;
  animated?: boolean;   // pulse during processing
  className?: string;
}

export function ProgressBar({
  value,
  label,
  animated = false,
  className,
}: ProgressBarProps) {
  const clamped = Math.min(100, Math.max(0, value));

  return (
    <div className={className}>
      {label && (
        <p className="mb-2 text-sm text-text-secondary">{label}</p>
      )}
      <div className="h-2 w-full overflow-hidden rounded-full bg-bg-border">
        <div
          className={cn(
            "h-full rounded-full bg-accent transition-all duration-500",
            animated && "animate-pulse-slow",
          )}
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
}
