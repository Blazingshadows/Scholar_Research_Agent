from pydantic import BaseModel, Field


class SimilarPaper(BaseModel):
    paper_id: str
    title: str
    similarity_score: float = Field(ge=0.0, le=1.0)
