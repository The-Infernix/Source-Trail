from app.domain.phase_f import PhaseFOutput
from app.domain.phase_f_args import PhaseFArgs
from app.interfaces.phase_f_service import PhaseFService


class VerificationStep:
    """Phase F: attach evidence to every detected contextual change."""

    def __init__(self, service: PhaseFService) -> None:
        self._service = service

    def verify(self, args: PhaseFArgs) -> PhaseFOutput:
        return self._service.verify(args)
