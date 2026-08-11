from pydantic import BaseModel

from app.domain.media import MediaIdentity
from app.domain.phase_b import PhaseBOutput
from app.domain.phase_c import PhaseCOutput


class PhaseDArgs(BaseModel):
    """Inputs for the Phase D source-matching service."""

    phase_b_output: PhaseBOutput
    phase_c_output: PhaseCOutput
    input_media: MediaIdentity | None = None
