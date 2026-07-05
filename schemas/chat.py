from typing import List

from pydantic import BaseModel


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    paper_id: str
    question: str


class ChatAnswer(BaseModel):
    answer: str
    sources: List[str]
