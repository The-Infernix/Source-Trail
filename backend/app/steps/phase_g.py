from app.domain.phase_g import PhaseGOutput
from app.domain.phase_g_args import PhaseGArgs
from app.interfaces.phase_g_service import PhaseGService


class GuidanceStep:
    """Phase G: turn the A->F evidence into responsible guidance."""

    def __init__(self, service: PhaseGService) -> None:
        self._service = service

    def analyze(self, args: PhaseGArgs) -> PhaseGOutput:
        return self._service.analyze(args)
