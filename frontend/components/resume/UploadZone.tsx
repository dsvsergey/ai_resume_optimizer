"use client";

import { useRef, useState } from "react";
import { Upload, FileText } from "lucide-react";
import { cn } from "@/lib/utils";
import { ProgressBar } from "@/components/ui/ProgressBar";

interface UploadZoneProps {
  onUpload: (file: File) => void;
  loading?: boolean;
  progress?: number;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function UploadZone({ onUpload, loading, progress }: UploadZoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  function handleFile(file: File) {
    setSelectedFile(file);
    onUpload(file);
  }

  function handleDrop(e: React.DragEvent) {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  }

  function handleChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file) handleFile(file);
  }

  return (
    <div
      className={cn(
        "relative rounded-2xl border-2 border-dashed p-12 text-center transition-all duration-150",
        dragOver
          ? "border-accent/60 bg-accent/5"
          : "border-bg-border hover:border-accent/40 hover:bg-accent/5",
        loading && "pointer-events-none",
      )}
      onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
      onDragLeave={() => setDragOver(false)}
      onDrop={handleDrop}
    >
      {loading ? (
        <div className="space-y-4">
          <p className="text-sm text-text-secondary">Uploading…</p>
          <ProgressBar value={progress ?? 0} animated />
        </div>
      ) : selectedFile ? (
        <div className="flex flex-col items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-accent/10">
            <FileText className="h-6 w-6 text-accent" />
          </div>
          <div>
            <p className="text-sm font-medium text-text-primary">{selectedFile.name}</p>
            <p className="text-xs text-text-secondary">{formatBytes(selectedFile.size)}</p>
          </div>
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            className="text-xs text-accent underline underline-offset-2 hover:text-accent-hover"
          >
            Change file
          </button>
        </div>
      ) : (
        <div className="flex flex-col items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-bg-surface">
            <Upload className="h-6 w-6 text-text-secondary" />
          </div>
          <div>
            <p className="text-sm font-medium text-text-primary">Drop your resume here</p>
            <p className="mt-1 text-xs text-text-muted">PDF or DOCX, max 10MB</p>
          </div>
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            className="mt-2 rounded-xl border border-bg-border bg-bg-surface px-4 py-2 text-sm text-text-secondary transition-all duration-150 hover:border-accent/40 hover:text-text-primary"
          >
            Choose file
          </button>
        </div>
      )}

      <input
        ref={inputRef}
        type="file"
        accept=".pdf,.docx,.doc"
        className="hidden"
        onChange={handleChange}
      />
    </div>
  );
}
