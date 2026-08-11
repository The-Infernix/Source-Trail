from app.domain.phase_d import PhaseDOutput
from app.domain.phase_d_args import PhaseDArgs
from app.interfaces.source_matcher import SourceMatcher


class SourceMatchingStep:
    """Phase D: turn candidate sources into an evidence-backed source trail."""

    def __init__(self, matcher: SourceMatcher) -> None:
        self._matcher = matcher

    def match(self, args: PhaseDArgs) -> PhaseDOutput:
        return self._matcher.build(args)
