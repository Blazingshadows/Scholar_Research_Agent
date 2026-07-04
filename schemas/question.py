from typing import Optional

from pydantic import BaseModel


class ReviewerQuestion(BaseModel):
    question: str
    related_claim: Optional[str] = None
