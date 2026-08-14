from typing import Literal

from pydantic import BaseModel, Field

Confidence = Literal["HIGH", "MODERATE", "LOW"]

StatementKind = Literal[
    "context_change",  # a dimension changed vs the earliest verified version
    "context_consistent",  # compared and found consistent (benign path)
    "provenance",  # origin established / not established
    "evidence_gap",  # something could not be verified
]


class GuidanceStatement(BaseModel):
    """One thing SourceTrail can responsibly say, grounded in A->F output.

    ``basis`` names the exact phase observation the statement rests on, so
    every statement is traceable to a finding, comparison or trail node.
    """

    text: str
    confidence: Confidence
    basis: str
    kind: StatementKind


class GuidanceBoundary(BaseModel):
    """The non-claims SourceTrail is bound by. Fixed text, never generated."""

    no_verdict: str = (
        "SourceTrail does not declare whether this claim is true or false."
    )
    no_intent: str = (
        "We do not attribute intent — we do not say anyone 'wanted to deceive'."
    )
    significance_is_yours: str = (
        "Whether the differences matter for the claim is for you to judge."
    )


class YourPart(BaseModel):
    """The one evidence-backed next action handed to the user.

    Deliberately a single action, not a checklist: the user's small part in
    participating responsibly. ``basis`` names the exact A->F observation the
    action rests on so it is always traceable.
    """

    headline: str
    why: str
    basis: str
    linksTo: str


class PhaseGOutput(BaseModel):
    """Phase G result: what SourceTrail can responsibly tell the user.

    Turns the evidence trail into statements we can make, uncertainties we
    must flag, and a question that hands the judgment back to the user.
    Deliberately has no assessment/verdict field: G never classifies the
    claim.
    """

    statements: list[GuidanceStatement] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    boundary: GuidanceBoundary = Field(default_factory=GuidanceBoundary)
    guidedQuestion: str = ""
    actions: list[str] = Field(default_factory=list)
    your_part: YourPart | None = None
    notes: list[str] = Field(default_factory=list)


__all__ = [
    "Confidence",
    "GuidanceBoundary",
    "GuidanceStatement",
    "PhaseGOutput",
    "StatementKind",
    "YourPart",
]
