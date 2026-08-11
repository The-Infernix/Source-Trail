from app.domain.phase_c import PhaseCOutput
from app.domain.phase_c_args import PhaseCArgs
from app.interfaces.phase_c_service import PhaseCService


class SourceDiscoveryAdapter:
    """Adapter so an orchestrator can call Phase C through its interface."""

    def __init__(self, service: PhaseCService) -> None:
        self._service = service

    def discover(self, args: PhaseCArgs) -> PhaseCOutput:
        return self._service.discover(args)
