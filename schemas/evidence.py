from pydantic import BaseModel

from schemas.enums import SupportStrength


class Evidence(BaseModel):
    claim_id: str
    evidence_text: str
    source_section: str
    support_strength: SupportStrength
