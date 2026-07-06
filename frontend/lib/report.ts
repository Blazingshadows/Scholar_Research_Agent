import type { Evidence } from "./types";

// Must match agents/report_agent.py's SECTION_SEPARATOR exactly - the backend
// joins report sections with this literal string.
const SECTION_SEPARATOR = "\n\n---\n\n";

/** Pull one section's body out of final_report by heading match (not position), stripping the heading line. */
export function extractSection(finalReport: string, heading: string): string {
  const section = finalReport.split(SECTION_SEPARATOR).find((s) => s.trim().startsWith(heading));
  if (!section) return "";
  return section.trim().slice(heading.length).trim();
}

/**
 * Client-side verdict label derived from the evidence strength mix - the
 * backend only produces free-form prose for Overall Assessment, no short
 * categorical field, so this is a lightweight heuristic, not a backend value.
 */
export function verdictLabel(evidence: Evidence[]): string {
  const total = evidence.length;
  if (total === 0) return "Unassessed";

  const strongRatio = evidence.filter((e) => e.support_strength === "Strong").length / total;
  const weakRatio = evidence.filter((e) => e.support_strength === "Weak").length / total;

  if (strongRatio >= 0.6 && weakRatio === 0) return "Well Supported";
  if (weakRatio >= 0.5) return "Weakly Supported";
  return "Moderately Supported";
}
