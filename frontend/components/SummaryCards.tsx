"use client";

import ReactMarkdown from "react-markdown";
import { extractSection, verdictLabel } from "@/lib/report";
import type { Evidence } from "@/lib/types";

interface SummaryCardsProps {
  finalReport: string;
  evidence: Evidence[];
}

const proseClass =
  "text-sm leading-relaxed [&_h3]:text-[13px] [&_h3]:font-bold [&_h3]:mt-3 [&_h3]:mb-1 [&_p]:mb-2 [&_ul]:list-disc [&_ul]:pl-5 [&_li]:mb-1 [&_strong]:font-semibold";

export default function SummaryCards({ finalReport, evidence }: SummaryCardsProps) {
  const execSummary = extractSection(finalReport, "## Executive Summary");
  const overallAssessment = extractSection(finalReport, "## Overall Assessment");
  const verdict = verdictLabel(evidence);

  return (
    <div className="flex gap-4 mb-6">
      <div className="flex-1 border border-[var(--border)] rounded-xl px-5 py-[18px] bg-[var(--card)]">
        <div className="text-[11px] font-bold tracking-wider uppercase text-[var(--muted)] mb-2">
          Executive Summary
        </div>
        <div className={proseClass}>
          <ReactMarkdown>{execSummary}</ReactMarkdown>
        </div>
      </div>
      <div className="flex-1 border border-[var(--border)] rounded-xl px-5 py-[18px] bg-[var(--card)]">
        <div className="text-[11px] font-bold tracking-wider uppercase text-[var(--accent)] mb-2">
          Overall Assessment — {verdict}
        </div>
        <div className={proseClass}>
          <ReactMarkdown>{overallAssessment}</ReactMarkdown>
        </div>
      </div>
    </div>
  );
}
