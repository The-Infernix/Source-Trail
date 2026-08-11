from pydantic import BaseModel

from app.domain.phase_d import PhaseDOutput
from app.domain.phase_e import PhaseEOutput


class PhaseFArgs(BaseModel):
    """Inputs for the Phase F verification service.

    F consumes what D (connections) and E (detected changes) already built;
    it never re-runs a broad investigation from scratch.
    """

    phase_d_output: PhaseDOutput
    phase_e_output: PhaseEOutput
    language: str | None = None
