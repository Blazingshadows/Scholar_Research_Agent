"use client";

import { pdfUrl } from "@/lib/api";
import type { WorkingMemory } from "@/lib/types";
import ClaimsTable from "./ClaimsTable";
import LimitationsQuestions from "./LimitationsQuestions";
import SummaryCards from "./SummaryCards";

export default function ReadyView({ data, onReset }: { data: WorkingMemory; onReset: () => void }) {
  const title = (data.paper_metadata.title as string) ?? "Skepticism Report";
  const paperId = data.paper_metadata.paper_id as string;
  const pageCount = data.paper_metadata.page_count as number | undefined;

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-[22px] font-extrabold tracking-tight m-0 leading-snug max-w-[760px]">{title}</h1>
        <button
          onClick={onReset}
          className="bg-[var(--card)] border border-[var(--border)] text-[var(--muted)] text-[12.5px] px-3 py-1.5 rounded-lg cursor-pointer shrink-0"
        >
          Upload another
        </button>
      </div>
      <div className="text-[13px] text-[var(--muted)] mb-[22px]">
        {pageCount ? `${pageCount} pages · ` : ""}
        {data.claims.length} claims flagged · full report available as PDF
      </div>

      <SummaryCards finalReport={data.final_report} evidence={data.evidence} />
      <ClaimsTable claims={data.claims} evidence={data.evidence} />
      <LimitationsQuestions limitations={data.limitations} questions={data.questions} />

      <a
        href={pdfUrl(paperId)}
        className="inline-block text-[var(--bg)] px-[22px] py-3 rounded-[10px] text-sm font-semibold no-underline"
        style={{ background: "var(--ink)" }}
      >
        Download full report (PDF) →
      </a>

      <details className="mt-6">
        <summary className="cursor-pointer text-sm font-semibold text-[var(--muted)]">
          Similar Papers Found ({data.similar_papers.length})
        </summary>
        <div className="mt-2.5 text-sm">
          {data.similar_papers.length === 0 && <div>No similar papers found in long-term memory yet.</div>}
          {data.similar_papers.map((p) => (
            <div key={p.paper_id}>
              - <strong>{p.title}</strong> (similarity: {p.similarity_score.toFixed(2)})
            </div>
          ))}
        </div>
      </details>

      <details className="mt-3">
        <summary className="cursor-pointer text-sm font-semibold text-[var(--muted)]">Raw Analysis Data (JSON)</summary>
        <pre className="mt-2.5 text-xs overflow-auto bg-[var(--tint)] p-3 rounded-lg max-h-[400px]">
          {JSON.stringify(data, null, 2)}
        </pre>
      </details>
    </div>
  );
}
