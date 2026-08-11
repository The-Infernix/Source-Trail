"""Phase D pipeline: source matching & trail construction."""

from app.adapters.deterministic_source_matcher import DeterministicSourceMatcher
from app.domain.phase_d import PhaseDOutput
from app.domain.phase_d_args import PhaseDArgs
from app.interfaces.source_matcher import SourceMatcher
from app.steps.phase_d import SourceMatchingStep


def run(args: PhaseDArgs, matcher: SourceMatcher | None = None) -> PhaseDOutput:
    matcher = matcher or DeterministicSourceMatcher()
    return SourceMatchingStep(matcher).match(args)
