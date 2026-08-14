"""Phase G pipeline: responsible guidance from the evidence trail."""

from app.adapters.deterministic_guidance_analyzer import (
    DeterministicGuidanceAnalyzer,
)
from app.domain.phase_g import PhaseGOutput
from app.domain.phase_g_args import PhaseGArgs
from app.interfaces.phase_g_service import PhaseGService
from app.steps.phase_g import GuidanceStep


def run(args: PhaseGArgs, service: PhaseGService | None = None) -> PhaseGOutput:
    service = service or DeterministicGuidanceAnalyzer()
    return GuidanceStep(service).analyze(args)
