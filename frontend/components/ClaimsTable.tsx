"use client";

import type { Claim, Evidence, SupportStrength } from "@/lib/types";

function badgeClasses(strength: SupportStrength): string {
  switch (strength) {
    case "Strong":
      return "bg-[var(--badge-strong-bg)] text-[var(--badge-strong-fg)]";
    case "Medium":
      return "bg-[var(--badge-medium-bg)] text-[var(--badge-medium-fg)]";
    case "Weak":
      return "bg-[var(--badge-weak-bg)] text-[var(--badge-weak-fg)]";
  }
}

function titleCase(value: string): string {
  return value
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export default function ClaimsTable({ claims, evidence }: { claims: Claim[]; evidence: Evidence[] }) {
  const evidenceByClaim = new Map(evidence.map((e) => [e.claim_id, e]));

  return (
    <table className="w-full border-collapse mb-[26px]">
      <thead>
        <tr className="border-b border-[var(--ink)]">
          {["Claim", "Type", "Section", "Support", "Evidence"].map((h) => (
            <th
              key={h}
              className="text-left text-[11px] font-bold uppercase tracking-wide pb-2.5 pr-2.5 text-[var(--muted)]"
            >
              {h}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {claims.map((c) => {
          const e = evidenceByClaim.get(c.id);
          return (
            <tr key={c.id} className="border-b border-[var(--border)]">
              <td className="py-3.5 pr-2.5 text-sm font-semibold max-w-[240px] align-top">{c.text}</td>
              <td className="py-3.5 pr-2.5 text-[13px] text-[var(--muted)] align-top whitespace-nowrap">
                {titleCase(c.claim_type)}
              </td>
              <td className="py-3.5 pr-2.5 text-[13px] text-[var(--muted)] align-top whitespace-nowrap">
                {c.section}
              </td>
              <td className="py-3.5 pr-2.5 align-top whitespace-nowrap">
                {e ? (
                  <span className={`${badgeClasses(e.support_strength)} text-[11.5px] font-bold px-2.5 py-0.5 rounded-full`}>
                    {e.support_strength}
                  </span>
                ) : (
                  "-"
                )}
              </td>
              <td className="py-3.5 text-[13px] text-[var(--muted)] leading-snug align-top">
                {e ? e.evidence_text : "no evidence retrieved"}
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}
