"use client";

import { useRef, useState } from "react";

interface IdleUploadProps {
  file: File | null;
  onFileSelected: (file: File | null) => void;
  onAnalyze: () => void;
}

export default function IdleUpload({ file, onFileSelected, onAnalyze }: IdleUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);

  function handleDrop(e: React.DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragOver(false);
    const dropped = e.dataTransfer.files?.[0];
    if (dropped && dropped.type === "application/pdf") onFileSelected(dropped);
  }

  return (
    <>
      <div
        role="button"
        tabIndex={0}
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        className="rounded-[14px] px-10 py-16 text-center cursor-pointer bg-[var(--tint)]"
        style={{
          border: `1.5px dashed ${dragOver ? "var(--accent)" : "var(--dash)"}`,
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept="application/pdf"
          className="hidden"
          onChange={(e) => onFileSelected(e.target.files?.[0] ?? null)}
        />
        <div className="text-lg font-semibold mb-2">Drop a research paper PDF, or click to browse</div>
        <div className="text-sm text-[var(--muted)]">
          We&apos;ll extract claims, map evidence, and flag what&apos;s weakly supported.
        </div>
      </div>

      {file && (
        <div className="mt-[18px] flex items-center justify-between bg-[var(--card)] border border-[var(--border)] rounded-[10px] px-[18px] py-[14px]">
          <div className="text-sm">
            <strong>{file.name}</strong>
          </div>
          <button
            onClick={onAnalyze}
            className="bg-[var(--accent)] text-[var(--accent-ink)] border-none px-[22px] py-[11px] text-sm font-semibold rounded-lg cursor-pointer"
          >
            Analyze Paper
          </button>
        </div>
      )}
    </>
  );
}
