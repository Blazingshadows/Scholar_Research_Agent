from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List

from agents import llm_client
from schemas.claim import Claim
from schemas.evidence import Evidence
from schemas.limitation import Limitation
from schemas.question import ReviewerQuestion
from schemas.similar_paper import SimilarPaper

SECTION_SEPARATOR = "\n\n---\n\n"

EXECUTIVE_SUMMARY_PROMPT = """Write a thorough executive summary (around 450-650 words) for a reviewer-style skepticism report about the paper "{title}".

Ground everything in the material below - do not invent claims, evidence, or limitations that are not listed.

Claims made by the paper:
{claims_block}

Evidence gathered for these claims:
{evidence_block}

Limitations identified:
{limitations_block}

Reviewer questions raised:
{questions_block}

Cover:
1. A short opening paragraph on what the paper is about and what it claims to contribute.
2. A claim-by-claim walkthrough of how well each claim is (or is not) backed by the gathered evidence - use a bullet list here, one bullet per claim, for readability.
3. A paragraph or bullet list on the most significant limitations and open concerns a reader should weigh before trusting the paper's conclusions.
4. A short closing paragraph orienting the reader to the rest of the report.

Mix flowing paragraphs with bullet points where bullets aid readability (especially the claim-by-claim walkthrough) - do not write it as one dense wall of prose. Write only the summary content - no top-level heading, no meta-commentary about these instructions.
"""

OVERALL_ASSESSMENT_PROMPT = """You are writing the "Overall Assessment" section of a reviewer-style skepticism report - the final, evaluative verdict, not a restatement of the executive summary that precedes it. Ground every statement in the material below - do not invent new critiques, claims, evidence, or limitations that are not already present.

Claims:
{claims_block}

Evidence gathered for these claims:
{evidence_block}

Limitations already identified:
{limitations_block}

Reviewer questions already raised:
{questions_block}

Write a thorough assessment (around 450-650 words total) structured with exactly these markdown sub-headings (use "### " for each, in this order):

### Strength of Evidence
Synthesize how well, on the whole, the claims are backed by evidence - which are well-supported, which are weak or unsupported, and why that matters. A short bullet list of claim-by-claim verdicts is welcome here alongside your synthesis.

### Key Concerns
Synthesize the most consequential limitations and open questions from above into a coherent picture of what is uncertain or missing. Bullet points are welcome for listing distinct concerns.

### Verdict
A closing judgment, in prose, on the overall trustworthiness and completeness of the paper's claims as presented. Describe the strength/weakness of the evidence base - do not declare any individual claim true or false, and do not introduce anything not already listed above.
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
        claims_block = self._claims_block(claims)
        evidence_block = self._evidence_block(claims, evidence_by_claim)
        limitations_block = self._limitations_block_text(limitations)
        questions_block = self._questions_block_text(questions)

        # Executive Summary and Overall Assessment are two independent LLM
        # calls - neither depends on the other's output - so run them
        # concurrently instead of paying for both sequentially.
        with ThreadPoolExecutor(max_workers=2) as executor:
            executive_summary_future = executor.submit(
                self._executive_summary_section,
                paper_metadata,
                claims_block,
                evidence_block,
                limitations_block,
                questions_block,
            )
            overall_assessment_future = executor.submit(
                self._overall_assessment_section, claims_block, evidence_block, limitations_block, questions_block
            )
            executive_summary = executive_summary_future.result()
            overall_assessment = overall_assessment_future.result()

        sections = [
            executive_summary,
            self._main_claims_section(claims),
            self._evidence_mapping_section(claims, evidence_by_claim),
            self._limitations_section(limitations),
            self._reviewer_questions_section(questions),
            overall_assessment,
        ]
        return SECTION_SEPARATOR.join(sections)

    @staticmethod
    def _cell(text: str) -> str:
        """Escape text for safe use inside a markdown table cell."""
        return text.replace("|", "\\|").replace("\n", " ").strip()

    @staticmethod
    def _group_evidence_by_claim(evidence: List[Evidence]) -> Dict[str, List[Evidence]]:
        grouped: Dict[str, List[Evidence]] = {}
        for e in evidence:
            grouped.setdefault(e.claim_id, []).append(e)
        return grouped

    @staticmethod
    def _claims_block(claims: List[Claim]) -> str:
        if not claims:
            return "None"
        return "\n".join(f"- {c.id} ({c.claim_type.value}, {c.section}): {c.text}" for c in claims)

    @staticmethod
    def _evidence_block(claims: List[Claim], evidence_by_claim: Dict[str, List[Evidence]]) -> str:
        lines = []
        for c in claims:
            entries = evidence_by_claim.get(c.id, [])
            if not entries:
                lines.append(f"- {c.id}: no evidence retrieved")
                continue
            for e in entries:
                lines.append(f"- {c.id} ({e.support_strength.value}): {e.evidence_text}")
        return "\n".join(lines) if lines else "None"

    @staticmethod
    def _limitations_block_text(limitations: List[Limitation]) -> str:
        if not limitations:
            return "None"
        return "\n".join(f"- [{lim.type.value}] {lim.description}" for lim in limitations)

    @staticmethod
    def _questions_block_text(questions: List[ReviewerQuestion]) -> str:
        if not questions:
            return "None"
        return "\n".join(f"- {q.question}" for q in questions)

    @staticmethod
    def _executive_summary_section(
        paper_metadata: Dict, claims_block: str, evidence_block: str, limitations_block: str, questions_block: str
    ) -> str:
        prompt = EXECUTIVE_SUMMARY_PROMPT.format(
            title=paper_metadata.get("title", "Untitled Paper"),
            claims_block=claims_block,
            evidence_block=evidence_block,
            limitations_block=limitations_block,
            questions_block=questions_block,
        )
        summary = llm_client.generate(prompt).strip()
        return f"## Executive Summary\n\n{summary}"

    @classmethod
    def _main_claims_section(cls, claims: List[Claim]) -> str:
        if not claims:
            return "## Main Claims\n\nNo claims were extracted."

        header = "| ID | Type | Section | Claim |\n|---|---|---|---|"
        rows = [
            f"| **{c.id}** | {c.claim_type.value.replace('_', ' ').title()} | {c.section} | {cls._cell(c.text)} |"
            for c in claims
        ]
        return "## Main Claims\n\n" + "\n".join([header, *rows])

    @classmethod
    def _evidence_mapping_section(cls, claims: List[Claim], evidence_by_claim: Dict[str, List[Evidence]]) -> str:
        rows = []
        for c in claims:
            entries = evidence_by_claim.get(c.id, [])
            if not entries:
                rows.append(f"| **{c.id}** | - | - | no evidence retrieved |")
                continue
            for e in entries:
                rows.append(
                    f"| **{c.id}** | **{e.support_strength.value}** | {e.source_section} | {cls._cell(e.evidence_text)} |"
                )

        if not rows:
            return "## Evidence Mapping\n\nNo evidence mapping available."

        header = "| Claim | Strength | Section | Evidence |\n|---|---|---|---|"
        return "## Evidence Mapping\n\n" + "\n".join([header, *rows])

    @classmethod
    def _limitations_section(cls, limitations: List[Limitation]) -> str:
        if not limitations:
            return "## Limitations\n\nNo limitations identified."

        header = "| Type | Description | Related Claim |\n|---|---|---|"
        rows = [
            f"| {lim.type.value.title()} | {cls._cell(lim.description)} | {lim.related_claim or '-'} |"
            for lim in limitations
        ]
        return "## Limitations\n\n" + "\n".join([header, *rows])

    @staticmethod
    def _reviewer_questions_section(questions: List[ReviewerQuestion]) -> str:
        if not questions:
            return "## Reviewer Questions\n\nNo reviewer questions generated."

        lines = [
            f"{i}. {q.question}" + (f" *(related to {q.related_claim})*" if q.related_claim else "")
            for i, q in enumerate(questions, start=1)
        ]
        return "## Reviewer Questions\n\n" + "\n".join(lines)

    @staticmethod
    def _overall_assessment_section(
        claims_block: str, evidence_block: str, limitations_block: str, questions_block: str
    ) -> str:
        prompt = OVERALL_ASSESSMENT_PROMPT.format(
            claims_block=claims_block,
            evidence_block=evidence_block,
            limitations_block=limitations_block,
            questions_block=questions_block,
        )
        assessment = llm_client.generate(prompt).strip()
        return f"## Overall Assessment\n\n{assessment}"
