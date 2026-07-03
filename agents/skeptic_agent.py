import json
import re
from typing import List, Tuple

from agents import llm_client
from schemas.claim import Claim
from schemas.enums import LimitationType
from schemas.evidence import Evidence
from schemas.limitation import Limitation
from schemas.question import ReviewerQuestion
from schemas.similar_paper import SimilarPaper

_VALID_LIMITATION_TYPES = {t.value for t in LimitationType}

SKEPTIC_PROMPT_TEMPLATE = """You are a skeptical peer reviewer analyzing a research paper's claims.

Claims:
{claims_block}

Evidence gathered for these claims:
{evidence_block}

Similar papers found in prior research (context only, not a novelty score):
{similar_papers_block}

Your task:
1. Cross-section consistency: check whether claims are consistent with each other and with the evidence (e.g. a claim in the abstract that isn't backed up in the results).
2. Limitation detection: identify explicit limitations (stated by the authors) and potential limitations (not stated, but reasonably inferred, e.g. single dataset, small sample size, narrow domain).
3. Reviewer questions: generate incisive, reviewer-style questions a critical reviewer would ask about specific claims.
4. Use the similar papers only as background context, not to score novelty or invalidate any claim.

Rules:
- Do not invent evidence that wasn't provided above.
- Do not declare any claim false or invalid - surface limitations and questions, not verdicts.
- Cite the related claim id for every limitation and question you produce.

Return JSON only, in this exact shape:
{{
  "assessments": [
    {{
      "related_claim": "claim_1",
      "limitation": {{"type": "potential", "description": "..."}},
      "question": "..."
    }}
  ]
}}
Use null for "limitation" or "question" fields that don't apply to a given assessment. Omit assessments entirely for claims with nothing noteworthy to report.
"""


class SkepticAgent:
    """Performs critical analysis: consistency checks, limitation detection, reviewer questions.

    The LLM's raw "assessments" are an internal working structure only -
    this agent exposes just the derived limitations and questions.
    """

    def analyze(
        self,
        claims: List[Claim],
        evidence: List[Evidence],
        similar_papers: List[SimilarPaper],
    ) -> Tuple[List[Limitation], List[ReviewerQuestion]]:
        if not claims:
            return [], []

        prompt = self._build_prompt(claims, evidence, similar_papers)
        response = llm_client.generate(prompt)
        assessments = self._parse_response(response)

        claim_ids = {c.id for c in claims}
        limitations: List[Limitation] = []
        questions: List[ReviewerQuestion] = []

        for item in assessments:
            if not isinstance(item, dict):
                continue

            related_claim = item.get("related_claim")
            if related_claim not in claim_ids:
                related_claim = None

            limitation = item.get("limitation")
            if isinstance(limitation, dict):
                lim_type = limitation.get("type")
                description = limitation.get("description")
                if lim_type in _VALID_LIMITATION_TYPES and description:
                    limitations.append(Limitation(type=lim_type, description=description, related_claim=related_claim))

            question = item.get("question")
            if isinstance(question, str) and question.strip():
                questions.append(ReviewerQuestion(question=question.strip(), related_claim=related_claim))

        return limitations, questions

    @staticmethod
    def _build_prompt(claims: List[Claim], evidence: List[Evidence], similar_papers: List[SimilarPaper]) -> str:
        evidence_by_claim: dict = {}
        for e in evidence:
            evidence_by_claim.setdefault(e.claim_id, []).append(e)

        claims_block = "\n".join(f"- {c.id} [{c.section}/{c.claim_type.value}]: {c.text}" for c in claims)

        evidence_lines = []
        for c in claims:
            entries = evidence_by_claim.get(c.id, [])
            if not entries:
                evidence_lines.append(f"- {c.id}: no evidence retrieved")
                continue
            for e in entries:
                evidence_lines.append(f"- {c.id} ({e.support_strength.value}): {e.evidence_text}")
        evidence_block = "\n".join(evidence_lines)

        if similar_papers:
            similar_block = "\n".join(f"- {p.title} (similarity {p.similarity_score:.2f})" for p in similar_papers)
        else:
            similar_block = "None found."

        return SKEPTIC_PROMPT_TEMPLATE.format(
            claims_block=claims_block,
            evidence_block=evidence_block,
            similar_papers_block=similar_block,
        )

    @staticmethod
    def _parse_response(response: str) -> List[dict]:
        match = re.search(r"\{.*\}", response, re.DOTALL)
        if not match:
            return []
        try:
            parsed = json.loads(match.group(0))
        except json.JSONDecodeError:
            return []
        if not isinstance(parsed, dict):
            return []
        assessments = parsed.get("assessments")
        return assessments if isinstance(assessments, list) else []
