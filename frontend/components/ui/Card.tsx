import { cn } from "@/lib/utils";

interface CardProps {
  padding?: "sm" | "md" | "lg";
  hover?: boolean;
  children: React.ReactNode;
  className?: string;
  onClick?: () => void;
}

const paddingStyles = {
  sm: "p-4",
  md: "p-6",
  lg: "p-8",
};

export function Card({
  padding = "md",
  hover = false,
  children,
  className,
  onClick,
}: CardProps) {
  return (
    <div
      onClick={onClick}
      className={cn(
        "rounded-2xl border border-bg-border bg-bg-surface",
        paddingStyles[padding],
        hover &&
          "cursor-pointer transition-all duration-150 hover:border-accent/40 hover:bg-bg-hover",
        className,
      )}
    >
      {children}
    </div>
  );
}
