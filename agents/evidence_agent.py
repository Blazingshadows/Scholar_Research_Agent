from typing import Dict, List

from agents import llm_client
from rag import chunking, retrieval
from schemas.claim import Claim
from schemas.enums import SupportStrength
from schemas.evidence import Evidence

NO_EVIDENCE_TEXT = "No supporting evidence found in the paper."

STRENGTH_PROMPT_TEMPLATE = """You are assessing how strongly a piece of evidence from a research paper supports a claim made in that same paper.

Claim: "{claim}"

Evidence (from the paper): "{evidence}"

Respond with exactly one word: Strong, Medium, or Weak.
- Strong: the evidence directly and explicitly confirms the claim (e.g. matching numbers/results).
- Medium: the evidence is relevant and partially supports the claim but is not fully explicit or complete.
- Weak: the evidence is only tangentially related or does not clearly support the claim.
"""


class EvidenceAgent:
    """Maps claims to supporting evidence retrieved from the current paper."""

    def map_evidence(self, paper_id: str, sections: Dict[str, str], claims: List[Claim]) -> List[Evidence]:
        chunks = chunking.chunk_sections(sections)
        retrieval.index_paper_chunks(paper_id, chunks)

        evidence: List[Evidence] = []
        for claim in claims:
            matches = retrieval.retrieve_relevant_chunks(paper_id, claim.text, top_k=1)
            if not matches:
                evidence.append(
                    Evidence(
                        claim_id=claim.id,
                        evidence_text=NO_EVIDENCE_TEXT,
                        source_section=claim.section,
                        support_strength=SupportStrength.WEAK,
                    )
                )
                continue

            best = matches[0]
            strength = self._assess_strength(claim.text, best["text"])
            evidence.append(
                Evidence(
                    claim_id=claim.id,
                    evidence_text=best["text"],
                    source_section=best["section"],
                    support_strength=strength,
                )
            )

        return evidence

    @staticmethod
    def _assess_strength(claim_text: str, evidence_text: str) -> SupportStrength:
        prompt = STRENGTH_PROMPT_TEMPLATE.format(claim=claim_text, evidence=evidence_text)
        response = llm_client.generate(prompt).strip().lower()
        if "strong" in response:
            return SupportStrength.STRONG
        if "medium" in response:
            return SupportStrength.MEDIUM
        return SupportStrength.WEAK
