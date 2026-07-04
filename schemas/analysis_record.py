from typing import List

from pydantic import BaseModel, Field

from schemas.claim import Claim
from schemas.limitation import Limitation
from schemas.question import ReviewerQuestion


class AnalysisRecord(BaseModel):
    paper_id: str
    title: str
    summary: str
    claims: List[Claim] = Field(default_factory=list)
    limitations: List[Limitation] = Field(default_factory=list)
    questions: List[ReviewerQuestion] = Field(default_factory=list)
