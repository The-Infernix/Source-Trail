from pydantic import BaseModel

from app.domain.claim import StructuredClaim


class PhaseBOutput(BaseModel):
    structured_claim: StructuredClaim
    claims: list[str]
    source_justification: str | None = None
