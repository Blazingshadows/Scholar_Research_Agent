"use client";

import type { Limitation, ReviewerQuestion } from "@/lib/types";

interface LimitationsQuestionsProps {
  limitations: Limitation[];
  questions: ReviewerQuestion[];
}

export default function LimitationsQuestions({ limitations, questions }: LimitationsQuestionsProps) {
  return (
    <div className="flex gap-8 mb-[26px]">
      <div className="flex-1">
        <div className="text-sm font-bold border-b border-[var(--border)] pb-1.5 mb-2.5">Limitations</div>
        {limitations.length === 0 && <div className="text-[13.5px] text-[var(--muted)]">None identified.</div>}
        {limitations.map((l, i) => (
          <div key={i} className="text-[13.5px] leading-relaxed mb-2">
            <span className="text-[10.5px] font-bold uppercase text-[var(--accent)] mr-1.5">{l.type}</span>
            {l.description}
          </div>
        ))}
      </div>
      <div className="flex-1">
        <div className="text-sm font-bold border-b border-[var(--border)] pb-1.5 mb-2.5">Reviewer Questions</div>
        {questions.length === 0 && <div className="text-[13.5px] text-[var(--muted)]">None generated.</div>}
        {questions.map((q, i) => (
          <div key={i} className="text-[13.5px] leading-relaxed mb-2">
            {i + 1}. {q.question}
          </div>
        ))}
      </div>
    </div>
  );
}
