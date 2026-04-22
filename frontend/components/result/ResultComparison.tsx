"use client";

import { useState } from "react";
import { cn } from "@/lib/utils";

interface ResultComparisonProps {
  original: string;
  optimized: string;
}

type DiffLine =
  | { type: "added"; text: string }
  | { type: "removed"; text: string }
  | { type: "unchanged"; text: string };

function diffLines(original: string, optimized: string): DiffLine[] {
  const origLines = original.split("\n");
  const optLines = optimized.split("\n");
  const origSet = new Set(origLines);
  const optSet = new Set(optLines);
  const result: DiffLine[] = [];

  // Simple sentence-level diff: mark lines added/removed/unchanged
  const allLines = [...new Set([...origLines, ...optLines])];
  for (const line of allLines) {
    if (!line.trim()) continue;
    if (origSet.has(line) && optSet.has(line)) {
      result.push({ type: "unchanged", text: line });
    } else if (!origSet.has(line) && optSet.has(line)) {
      result.push({ type: "added", text: line });
    } else if (origSet.has(line) && !optSet.has(line)) {
      result.push({ type: "removed", text: line });
    }
  }
  return result;
}

function TextPanel({ content, label }: { content: string; label: string }) {
  return (
    <div className="flex flex-col gap-2">
      <p className="text-xs font-medium uppercase tracking-wider text-text-muted">{label}</p>
      <div className="max-h-96 overflow-y-auto rounded-xl border border-bg-border bg-bg-surface p-4">
        <pre className="whitespace-pre-wrap font-mono text-sm leading-relaxed text-text-primary">
          {content}
        </pre>
      </div>
    </div>
  );
}

function DiffPanel({ original, optimized }: { original: string; optimized: string }) {
  const lines = diffLines(original, optimized);

  return (
    <div className="flex flex-col gap-2">
      <p className="text-xs font-medium uppercase tracking-wider text-text-muted">
        Optimized
      </p>
      <div className="max-h-96 overflow-y-auto rounded-xl border border-bg-border bg-bg-surface p-4">
        <div className="space-y-1 font-mono text-sm leading-relaxed">
          {lines.map((line, i) => (
            <div
              key={i}
              className={cn(
                "rounded px-1",
                line.type === "added" &&
                  "border-l-2 border-success bg-success/10 text-success",
                line.type === "removed" &&
                  "border-l-2 border-danger bg-danger/10 text-danger line-through opacity-60",
                line.type === "unchanged" && "text-text-primary",
              )}
            >
              {line.text}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function ResultComparison({ original, optimized }: ResultComparisonProps) {
  const [activeTab, setActiveTab] = useState<"original" | "optimized">("original");

  return (
    <>
      {/* Desktop: split view */}
      <div className="hidden gap-4 md:grid md:grid-cols-2">
        <TextPanel content={original} label="Original" />
        <DiffPanel original={original} optimized={optimized} />
      </div>

      {/* Mobile: tabs */}
      <div className="md:hidden">
        <div className="mb-3 flex rounded-xl border border-bg-border bg-bg-surface p-1">
          {(["original", "optimized"] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={cn(
                "flex-1 rounded-lg py-2 text-sm font-medium capitalize transition-all duration-150",
                activeTab === tab
                  ? "bg-accent/10 text-accent"
                  : "text-text-secondary hover:text-text-primary",
              )}
            >
              {tab}
            </button>
          ))}
        </div>
        {activeTab === "original" ? (
          <TextPanel content={original} label="Original" />
        ) : (
          <DiffPanel original={original} optimized={optimized} />
        )}
      </div>
    </>
  );
}
