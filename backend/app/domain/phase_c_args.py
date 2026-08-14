from pydantic import BaseModel

from app.domain.phase_b import PhaseBOutput


class PhaseCArgs(BaseModel):
    """Inputs for the Phase C source-discovery service."""

    phase_b_output: PhaseBOutput
    language: str | None = None
    suggested_queries: list[str] = []
