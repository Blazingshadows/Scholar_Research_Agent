from pydantic import BaseModel

from schemas.enums import ClaimType


class Claim(BaseModel):
    id: str
    text: str
    section: str
    claim_type: ClaimType
