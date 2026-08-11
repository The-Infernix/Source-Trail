from typing import Protocol

from app.domain.phase_e import PhaseEOutput
from app.domain.phase_e_args import PhaseEArgs


class PhaseEService(Protocol):
    def analyze(self, args: PhaseEArgs) -> PhaseEOutput: ...
