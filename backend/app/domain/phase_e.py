from typing import Literal

from pydantic import BaseModel

ChangeType = Literal["same", "mismatch", "reframing", "missing", "added", "unknown"]


class ContextComparison(BaseModel):
    """One dimension compared between original and current context.

    Records what changed and how — it does not decide what the change means
    for the claim's truth. That is Phase G's job.
    """

    dimension: str
    original: str | None = None
    current: str | None = None
    change_type: ChangeType
    detail: str | None = None


class ContextPair(BaseModel):
    """The reconstructed context on one side of the comparison."""

    label: str = ""
    date: str | None = None
    location: str | None = None
    event: str | None = None
    caption: str | None = None
    publisher: str | None = None
    photographer: str | None = None


class PhaseEOutput(BaseModel):
    """Phase E result: what changed between the connected sources.

    Detect and explain contextual differences. Deliberately has no
    assessment/verdict field.

    ``origin_found`` is True only when the origin being compared was verified
    as the same media (a SAME_MEDIA edge connects it to the submitted media).
    A source that is merely about the same subject is not an origin, and
    without a verified origin no context comparison is performed.
    """

    original: ContextPair
    current: ContextPair
    comparisons: list[ContextComparison] = []
    origin_found: bool = False
    notes: list[str] = []
