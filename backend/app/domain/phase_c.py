from typing import Literal

from pydantic import BaseModel

from app.domain.claim import StructuredClaim
from app.domain.source import CandidateSource

Coverage = Literal["primary", "corroborated", "partial", "none"]


class PhaseCOutput(BaseModel):
    """Phase C result: candidate sources discovered for a structured claim.

    No verdict here. Phase C only gathers and surfaces candidate sources,
    so a later phase can weigh them.
    """

    structured_claim: StructuredClaim
    queries: list[str] = []
    sources: list[CandidateSource] = []
    coverage: Coverage = "none"
    notes: list[str] = []
