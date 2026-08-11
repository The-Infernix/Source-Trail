from app.domain.phase_e import PhaseEOutput
from app.domain.phase_e_args import PhaseEArgs
from app.interfaces.phase_e_service import PhaseEService


class ContextAnalysisStep:
    """Phase E: compare the origin context against the current context."""

    def __init__(self, service: PhaseEService) -> None:
        self._service = service

    def analyze(self, args: PhaseEArgs) -> PhaseEOutput:
        return self._service.analyze(args)
