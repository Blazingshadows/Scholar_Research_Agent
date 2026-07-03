from typing import List, Optional

from memory import long_term_memory
from schemas.analysis_record import AnalysisRecord
from schemas.claim import Claim
from schemas.limitation import Limitation
from schemas.similar_paper import SimilarPaper


class MemoryAgent:
    """Persists analysis results to and retrieves similar papers from long-term memory."""

    def store_analysis(self, record: AnalysisRecord) -> None:
        long_term_memory.store_analysis_record(record)

    def retrieve_similar_papers(
        self,
        paper_metadata: dict,
        claims: List[Claim],
        limitations: Optional[List[Limitation]] = None,
    ) -> List[SimilarPaper]:
        query_text = self._build_query_text(paper_metadata, claims, limitations)
        paper_id = paper_metadata.get("paper_id")
        return long_term_memory.find_similar_papers(query_text, exclude_paper_id=paper_id)

    @staticmethod
    def _build_query_text(
        paper_metadata: dict,
        claims: List[Claim],
        limitations: Optional[List[Limitation]],
    ) -> str:
        parts = [paper_metadata.get("title", "")]
        parts.extend(claim.text for claim in claims)
        if limitations:
            parts.extend(limitation.description for limitation in limitations)
        return "\n".join(part for part in parts if part)
