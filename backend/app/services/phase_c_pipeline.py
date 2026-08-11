"""Phase C pipeline: source discovery for a single structured claim."""

from app.domain.phase_c import PhaseCOutput
from app.domain.phase_c_args import PhaseCArgs
from app.interfaces.search_provider import SearchProvider
from app.steps.phase_c import SourceDiscoveryStep


def run(
    args: PhaseCArgs, search_provider: SearchProvider | None = None
) -> PhaseCOutput:
    step = SourceDiscoveryStep(search_provider)
    return step.discover(args)
