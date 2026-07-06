"use client";

import { extractSection, verdictLabel } from "@/lib/report";
import type { Evidence } from "@/lib/types";

interface SummaryCardsProps {
  finalReport: string;
  evidence: Evidence[];
}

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
        <div className="text-sm leading-relaxed whitespace-pre-line">{execSummary}</div>
      </div>
      <div className="flex-1 border border-[var(--border)] rounded-xl px-5 py-[18px] bg-[var(--card)]">
        <div className="text-[11px] font-bold tracking-wider uppercase text-[var(--accent)] mb-2">
          Overall Assessment — {verdict}
        </div>
        <div className="text-sm leading-relaxed whitespace-pre-line">{overallAssessment}</div>
      </div>
    </div>
  );
}
