from typing import Dict, List

from agents import llm_client
from schemas.claim import Claim
from schemas.evidence import Evidence
from schemas.limitation import Limitation
from schemas.question import ReviewerQuestion
from schemas.similar_paper import SimilarPaper

EXECUTIVE_SUMMARY_PROMPT = """Write a concise (3-5 sentence) executive summary for a skepticism report about the paper "{title}".

The paper makes {num_claims} claim(s), and this analysis surfaced {num_limitations} limitation(s).

Write only the summary paragraph - no heading, no bullet points, no commentary about these instructions.
"""

OVERALL_ASSESSMENT_PROMPT = """You are writing the "Overall Assessment" section of a reviewer-style skepticism report. Ground every statement in the material below - do not invent new critiques, claims, or limitations that are not already present.

Claims:
{claims_block}

Limitations already identified:
{limitations_block}

Reviewer questions already raised:
{questions_block}

Write a short (3-6 sentence) overall assessment synthesizing the above. Do not introduce new limitations or questions not listed above. Do not declare any claim true or false - describe the overall strength/weakness of the evidence base as presented.
"""


class ReportAgent:
    """Generates the final markdown skepticism report from working memory contents."""

    def generate_report(
        self,
        paper_metadata: Dict,
        claims: List[Claim],
        evidence: List[Evidence],
        limitations: List[Limitation],
        questions: List[ReviewerQuestion],
        similar_papers: List[SimilarPaper],
    ) -> str:
        evidence_by_claim = self._group_evidence_by_claim(evidence)

        sections = [
            self._executive_summary_section(paper_metadata, claims, limitations),
            self._main_claims_section(claims),
            self._evidence_mapping_section(claims, evidence_by_claim),
            self._limitations_section(limitations),
            self._reviewer_questions_section(questions),
            self._overall_assessment_section(claims, limitations, questions),
        ]
        return "\n\n".join(sections)

    @staticmethod
    def _group_evidence_by_claim(evidence: List[Evidence]) -> Dict[str, List[Evidence]]:
        grouped: Dict[str, List[Evidence]] = {}
        for e in evidence:
            grouped.setdefault(e.claim_id, []).append(e)
        return grouped

    @staticmethod
    def _executive_summary_section(paper_metadata: Dict, claims: List[Claim], limitations: List[Limitation]) -> str:
        prompt = EXECUTIVE_SUMMARY_PROMPT.format(
            title=paper_metadata.get("title", "Untitled Paper"),
            num_claims=len(claims),
            num_limitations=len(limitations),
        )
        summary = llm_client.generate(prompt).strip()
        return f"## Executive Summary\n\n{summary}"

    @staticmethod
    def _main_claims_section(claims: List[Claim]) -> str:
        if not claims:
            lines = ["No claims were extracted."]
        else:
            lines = [f"- **{c.id}** ({c.claim_type.value}, {c.section}): {c.text}" for c in claims]
        return "## Main Claims\n\n" + "\n".join(lines)

    @staticmethod
    def _evidence_mapping_section(claims: List[Claim], evidence_by_claim: Dict[str, List[Evidence]]) -> str:
        lines = []
        for c in claims:
            entries = evidence_by_claim.get(c.id, [])
            if not entries:
                lines.append(f"- **{c.id}**: no evidence retrieved")
                continue
            for e in entries:
                lines.append(f"- **{c.id}** [{e.support_strength.value}] ({e.source_section}): {e.evidence_text}")
        if not lines:
            lines = ["No evidence mapping available."]
        return "## Evidence Mapping\n\n" + "\n".join(lines)

    @staticmethod
    def _limitations_section(limitations: List[Limitation]) -> str:
        if not limitations:
            lines = ["No limitations identified."]
        else:
            lines = [
                f"- [{l.type.value}] {l.description}" + (f" (related to {l.related_claim})" if l.related_claim else "")
                for l in limitations
            ]
        return "## Limitations\n\n" + "\n".join(lines)

    @staticmethod
    def _reviewer_questions_section(questions: List[ReviewerQuestion]) -> str:
        if not questions:
            lines = ["No reviewer questions generated."]
        else:
            lines = [
                f"- {q.question}" + (f" (related to {q.related_claim})" if q.related_claim else "") for q in questions
            ]
        return "## Reviewer Questions\n\n" + "\n".join(lines)

    @staticmethod
    def _overall_assessment_section(
        claims: List[Claim],
        limitations: List[Limitation],
        questions: List[ReviewerQuestion],
    ) -> str:
        prompt = OVERALL_ASSESSMENT_PROMPT.format(
            claims_block="\n".join(f"- {c.id}: {c.text}" for c in claims) or "None",
            limitations_block="\n".join(f"- {l.description}" for l in limitations) or "None",
            questions_block="\n".join(f"- {q.question}" for q in questions) or "None",
        )
        assessment = llm_client.generate(prompt).strip()
        return f"## Overall Assessment\n\n{assessment}"
