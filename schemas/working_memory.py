from typing import Any, Dict, List

from pydantic import BaseModel, Field

from schemas.claim import Claim
from schemas.evidence import Evidence
from schemas.limitation import Limitation
from schemas.question import ReviewerQuestion
from schemas.similar_paper import SimilarPaper


class WorkingMemory(BaseModel):
    paper_metadata: Dict[str, Any] = Field(default_factory=dict)
    sections: Dict[str, str] = Field(default_factory=dict)
    claims: List[Claim] = Field(default_factory=list)
    evidence: List[Evidence] = Field(default_factory=list)
    limitations: List[Limitation] = Field(default_factory=list)
    questions: List[ReviewerQuestion] = Field(default_factory=list)
    similar_papers: List[SimilarPaper] = Field(default_factory=list)
    final_report: str = ""
