from pydantic import BaseModel

from app.domain.phase_b import PhaseBOutput
from app.domain.phase_d import PhaseDOutput
from app.domain.phase_e import PhaseEOutput
from app.domain.phase_f import PhaseFOutput


class PhaseGArgs(BaseModel):
    """Inputs for the Phase G guidance service.

    G consumes the frozen A->F outputs only; it never re-runs an
    investigation from scratch.
    """

    phase_b_output: PhaseBOutput
    phase_d_output: PhaseDOutput
    phase_e_output: PhaseEOutput
    phase_f_output: PhaseFOutput
