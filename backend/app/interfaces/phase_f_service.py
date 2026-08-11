from typing import Protocol

from app.domain.phase_f import PhaseFOutput
from app.domain.phase_f_args import PhaseFArgs


class PhaseFService(Protocol):
    def verify(self, args: PhaseFArgs) -> PhaseFOutput: ...
