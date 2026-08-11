from typing import Protocol

from app.domain.phase_d import PhaseDOutput
from app.domain.phase_d_args import PhaseDArgs


class SourceMatcher(Protocol):
    def build(self, args: PhaseDArgs) -> PhaseDOutput: ...
