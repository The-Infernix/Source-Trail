from app.domain.verification_result import (
    EvidenceItem,
    EvidenceStrength,
    EvidenceType,
    VerificationFinding,
    VerificationResult,
)


class PhaseFOutput(VerificationResult):
    """Phase F result: evidence attached to every detected contextual change.

    Verification, not judgment. The final assessment is Phase G's decision.
    """


__all__ = [
    "PhaseFOutput",
    "EvidenceItem",
    "EvidenceStrength",
    "EvidenceType",
    "VerificationFinding",
    "VerificationResult",
]
