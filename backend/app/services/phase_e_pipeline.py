"""Phase E pipeline: context analysis for a matched trail."""

from app.adapters.deterministic_context_analyzer import DeterministicContextAnalyzer
from app.domain.phase_e import PhaseEOutput
from app.domain.phase_e_args import PhaseEArgs
from app.interfaces.phase_e_service import PhaseEService
from app.steps.phase_e import ContextAnalysisStep


def run(args: PhaseEArgs, service: PhaseEService | None = None) -> PhaseEOutput:
    service = service or DeterministicContextAnalyzer()
    return ContextAnalysisStep(service).analyze(args)
