from typing import Protocol

from app.domain.phase_c import PhaseCOutput
from app.domain.phase_c_args import PhaseCArgs


class PhaseCService(Protocol):
    def discover(self, args: PhaseCArgs) -> PhaseCOutput: ...
