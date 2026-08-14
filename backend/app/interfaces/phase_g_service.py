from typing import Protocol

from app.domain.phase_g import PhaseGOutput
from app.domain.phase_g_args import PhaseGArgs


class PhaseGService(Protocol):
    def analyze(self, args: PhaseGArgs) -> PhaseGOutput: ...
