interface MatchScoreProps {
  value: number; // 0–100
  size?: "sm" | "lg";
}

function getColor(value: number): string {
  if (value >= 70) return "#22c55e"; // success
  if (value >= 40) return "#f59e0b"; // warning
  return "#ef4444";                  // danger
}

/** Circular SVG ring around the score number. */
function RingChart({ value, color }: { value: number; color: string }) {
  const radius = 40;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (value / 100) * circumference;

  return (
    <svg
      viewBox="0 0 100 100"
      className="absolute inset-0 h-full w-full -rotate-90"
    >
      {/* Track */}
      <circle
        cx="50"
        cy="50"
        r={radius}
        fill="none"
        stroke="#2a2a2a"
        strokeWidth="8"
      />
      {/* Fill */}
      <circle
        cx="50"
        cy="50"
        r={radius}
        fill="none"
        stroke={color}
        strokeWidth="8"
        strokeLinecap="round"
        strokeDasharray={circumference}
        strokeDashoffset={strokeDashoffset}
        style={{ transition: "stroke-dashoffset 0.6s ease" }}
      />
    </svg>
  );
}

export function MatchScore({ value, size = "lg" }: MatchScoreProps) {
  const color = getColor(value);
  const containerSize = size === "lg" ? "h-32 w-32" : "h-20 w-20";
  const scoreSize = size === "lg" ? "text-5xl" : "text-3xl";

  return (
    <div className="flex flex-col items-center gap-2">
      <div className={`relative ${containerSize}`}>
        <RingChart value={value} color={color} />
        <div className="absolute inset-0 flex items-center justify-center">
          <span
            className={`${scoreSize} font-bold leading-none`}
            style={{ color }}
          >
            {value}
          </span>
        </div>
      </div>
      <span className="text-sm text-text-secondary">Match Score</span>
    </div>
  );
}
