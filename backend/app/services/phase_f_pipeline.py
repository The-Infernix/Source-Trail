"""Phase F pipeline: verification of each detected contextual change."""

from app.adapters.deterministic_evidence_matcher import DeterministicEvidenceMatcher
from app.domain.phase_f import PhaseFOutput
from app.domain.phase_f_args import PhaseFArgs
from app.interfaces.phase_f_service import PhaseFService
from app.steps.phase_f import VerificationStep


def run(args: PhaseFArgs, service: PhaseFService | None = None) -> PhaseFOutput:
    service = service or DeterministicEvidenceMatcher()
    return VerificationStep(service).verify(args)
