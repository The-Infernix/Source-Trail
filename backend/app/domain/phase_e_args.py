from pydantic import BaseModel

from app.domain.phase_b import PhaseBOutput
from app.domain.phase_d import PhaseDOutput


class PhaseEArgs(BaseModel):
    """Inputs for the Phase E context-analysis service."""

    phase_b_output: PhaseBOutput
    phase_d_output: PhaseDOutput
