"use client";

export default function ProcessingView({ fileName }: { fileName: string }) {
  return (
    <div className="py-[100px] text-center">
      <div
        className="w-9 h-9 mx-auto mb-[18px] rounded-full border-[3px] border-[var(--border)]"
        style={{ borderTopColor: "var(--accent)", animation: "spin 0.9s linear infinite" }}
      />
      <div className="text-[17px] font-semibold">Reading {fileName}…</div>
      <div className="text-sm text-[var(--muted)] mt-1.5">
        Extracting claims, mapping evidence, drafting the skeptic report.
      </div>
      <div className="max-w-[520px] mx-auto mt-9 flex flex-col gap-2.5">
        {[100, 88, 70].map((width, i) => (
          <div
            key={width}
            className="h-3 rounded-md"
            style={{
              background: "var(--skeleton)",
              width: `${width}%`,
              animation: `pulse 1.4s ease-in-out infinite ${i * 0.15}s`,
            }}
          />
        ))}
      </div>
    </div>
  );
}
