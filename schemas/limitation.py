from typing import Optional

from pydantic import BaseModel

from schemas.enums import LimitationType


class Limitation(BaseModel):
    type: LimitationType
    description: str
    related_claim: Optional[str] = None
