import json
import re
from typing import Dict, List

from agents import llm_client
from schemas.claim import Claim
from schemas.enums import ClaimType

_VALID_CLAIM_TYPES = {t.value for t in ClaimType}

PROMPT_TEMPLATE = """You are extracting research claims from a section of an academic paper.

Section: {section}

Text:
\"\"\"
{text}
\"\"\"

Extract only claims the authors make about their own work's performance, novelty,
generalization, or practical impact. Ignore definitions, background information,
related work descriptions, and citations that do not themselves state a claim.

Return a JSON array only, with no extra commentary. Each item must have:
- "text": the claim, quoted or closely paraphrased from the section
- "claim_type": one of [{claim_types}]

If there are no such claims in this section, return [].
"""


class ClaimAgent:
    """Extracts and deduplicates research claims from paper sections."""

    def extract_claims(self, sections: Dict[str, str]) -> List[Claim]:
        raw_claims: List[dict] = []
        for section, text in sections.items():
            if not text or not text.strip():
                continue
            raw_claims.extend(self._extract_from_section(section, text))

        return self._deduplicate(raw_claims)

    def _extract_from_section(self, section: str, text: str) -> List[dict]:
        prompt = PROMPT_TEMPLATE.format(
            section=section,
            text=text,
            claim_types=", ".join(sorted(_VALID_CLAIM_TYPES)),
        )
        response = llm_client.generate(prompt)
        items = self._parse_response(response)

        results = []
        for item in items:
            if not isinstance(item, dict):
                continue
            claim_text = item.get("text")
            claim_type = item.get("claim_type")
            if not claim_text or claim_type not in _VALID_CLAIM_TYPES:
                continue
            results.append({"text": claim_text.strip(), "section": section, "claim_type": claim_type})
        return results

    @staticmethod
    def _parse_response(response: str) -> List[dict]:
        match = re.search(r"\[.*\]", response, re.DOTALL)
        if not match:
            return []
        try:
            parsed = json.loads(match.group(0))
        except json.JSONDecodeError:
            return []
        return parsed if isinstance(parsed, list) else []

    @staticmethod
    def _deduplicate(raw_claims: List[dict]) -> List[Claim]:
        seen = set()
        claims: List[Claim] = []
        for item in raw_claims:
            key = item["text"].strip().lower()
            if key in seen:
                continue
            seen.add(key)
            claims.append(
                Claim(
                    id=f"claim_{len(claims) + 1}",
                    text=item["text"],
                    section=item["section"],
                    claim_type=item["claim_type"],
                )
            )
        return claims
