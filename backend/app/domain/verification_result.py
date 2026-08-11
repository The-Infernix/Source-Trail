from typing import Literal

from pydantic import BaseModel

EvidenceType = Literal["PRIMARY", "SUPPORTING", "CONFLICTING", "INSUFFICIENT"]
EvidenceStrength = Literal["STRONG", "MODERATE", "WEAK"]


class EvidenceItem(BaseModel):
    """One piece of evidence attached to a detected contextual change.

    Points at an actual trail node. No verdict is implied by the evidence
    itself; it only supports (or fails to support) an observation.
    """

    source_id: str
    source_label: str
    domain: str | None = None
    evidence_type: EvidenceType
    strength: EvidenceStrength
    supports: list[str] = []
    group_id: str | None = None


class VerificationFinding(BaseModel):
    """Evidence attached to a single detected contextual change."""

    dimension: str
    original: str | None = None
    current: str | None = None
    change_type: str
    evidence: list[EvidenceItem] = []
    evidence_summary: str | None = None


class VerificationResult(BaseModel):
    """All per-change findings. Deliberately has no assessment/verdict field."""

    findings: list[VerificationFinding] = []
    notes: list[str] = []
    verified_at: str | None = None
