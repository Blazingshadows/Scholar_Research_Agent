"use client";

export interface ToastState {
  type: "processing" | "ready";
  message: string;
}

export default function Toast({ toast }: { toast: ToastState }) {
  return (
    <div
      className="absolute top-5 right-5 bg-[var(--card)] border border-[var(--border)] rounded-[10px] px-4 py-3 flex items-center gap-2.5 max-w-[340px] z-10 shadow-[0_8px_24px_rgba(15,30,32,0.12)]"
      style={{ animation: "riseIn 0.25s ease-out" }}
    >
      {toast.type === "processing" ? (
        <div
          className="w-4 h-4 rounded-full border-2 border-[var(--border)] shrink-0"
          style={{ borderTopColor: "var(--accent)", animation: "spin 0.9s linear infinite" }}
        />
      ) : (
        <div className="w-4 h-4 rounded-full shrink-0" style={{ background: "var(--good)" }} />
      )}
      <div className="text-[13.5px] leading-snug">{toast.message}</div>
    </div>
  );
}
