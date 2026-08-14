from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Assessment = Literal[
    "SUPPORTED",
    "MISLEADING_CONTEXT",
    "CONTRADICTED",
    "UNVERIFIED",
    "INSUFFICIENT_EVIDENCE",
    # No verdict yet: A->F ran, Phase G (the judgment layer) has not.
    "NO_VERDICT",
]

# Whether Phase E actually performed a context comparison. "INSUFFICIENT"
# means no reliable origin was established (no source was verified as the
# same media), so the trail is discovery-only and context was not compared.
ContextStatus = Literal["COMPARED", "INSUFFICIENT"]

ChangeType = Literal["changed", "missing", "same"]
TrailKind = Literal["origin", "article", "social", "viral"]
InputType = Literal["text", "image", "screenshot", "url"]


class InvestigationRequest(BaseModel):
    """Input to an investigation. `type` names the media type; `content`
    carries the text, link or URL to investigate."""

    input_type: InputType = Field(alias="type", default="text")
    content: str = Field(max_length=10_000)
    text: str | None = Field(default=None, max_length=10_000)

    model_config = ConfigDict(populate_by_name=True)

    @field_validator("content")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("content must not be blank")
        return value


class EvidenceItem(BaseModel):
    title: str
    description: str
    source: str | None = None
    url: str | None = None


class EvidenceGroups(BaseModel):
    primary: list[EvidenceItem]
    supporting: list[EvidenceItem]
    conflicting: list[EvidenceItem]


class ContextPoint(BaseModel):
    dimension: str
    original: str
    current: str
    type: ChangeType


class TrailNode(BaseModel):
    label: str
    detail: str | None = None
    kind: TrailKind


class ContextBlock(BaseModel):
    """A single version of the context — the original or the current one."""

    label: str
    date: str
    location: str
    caption: str
    source: str


class LensSource(BaseModel):
    """Level 1 of the Independence Lens: every source found on the trail."""

    name: str
    domain: str | None = None
    role: str | None = None


class LensPublisher(BaseModel):
    """Level 2 of the Independence Lens: sources grouped by publisher.

    Multiple sources inside one publisher are the same publisher, not multiple
    independent confirmations.
    """

    publisher: str
    sourceCount: int
    independent: bool


class IndependentGroup(BaseModel):
    """Level 3 of the Independence Lens: a distinct evidence group.

    Describes the evidence *structure* only — it never implies a truth verdict.
    """

    publisher: str
    evidenceTypes: list[str] = []
    note: str | None = None


class SourceIndependence(BaseModel):
    """The three-level Independence Lens.

    Sources != Publishers != Independent evidence groups. The lens makes it
    visible that several websites repeating the same source are not several
    confirmations.
    """

    conclusion: str
    sources: list[LensSource] = []
    publishers: list[LensPublisher] = []
    groups: list[IndependentGroup] = []


class YourPart(BaseModel):
    """The one evidence-backed next action handed to the user.

    ``basis`` names the exact A->F observation the action rests on, so the
    action is always traceable. This is deliberately a single action, not a
    checklist.
    """

    headline: str
    why: str
    basis: str
    linksTo: str


class ChecklistItem(BaseModel):
    """One item on the Evidence Checklist.

    Conservative by construction: ``verified=True`` only when Phase F actually
    has PRIMARY/SUPPORTING evidence for it. Text never uses "False", "Fake" or
    "Untrustworthy".
    """

    text: str
    evidence: list[str] = []
    verified: bool


class EvidenceChecklist(BaseModel):
    """What we verified vs what we couldn't verify.

    Replaces an abstract confidence ladder in the youth UI: observable
    checkmarks instead of a score.
    """

    verified: list[ChecklistItem] = []
    notVerified: list[ChecklistItem] = []


class Learning(BaseModel):
    whatHappened: str
    whyMisleading: str
    techniques: list[str]
    takeaway: str
    nextTime: str


GuidanceConfidence = Literal["HIGH", "MODERATE", "LOW"]


class GuidanceStatement(BaseModel):
    text: str
    confidence: GuidanceConfidence
    basis: str
    kind: str


class GuidanceBoundary(BaseModel):
    no_verdict: str
    no_intent: str
    significance_is_yours: str


class GuidanceBlock(BaseModel):
    """Phase G output: what SourceTrail can responsibly tell the user.

    Statements are evidence-grounded; the boundary lists what the engine will
    never claim. ``guidedQuestion`` hands the judgment back to the user.
    """

    statements: list[GuidanceStatement]
    uncertainties: list[str]
    boundary: GuidanceBoundary
    guidedQuestion: str
    actions: list[str]


class Investigation(BaseModel):
    """The full investigation contract shared with the frontend.

    Mirrors `frontend/lib/types.ts` exactly. This is the single source of
    truth for the investigation payload.
    """

    id: str
    claim: str
    entities: list[str]
    assessment: Assessment
    assessmentLabel: str
    contextStatus: ContextStatus
    summary: str
    originalSource: ContextBlock
    currentContext: ContextBlock
    changes: list[ContextPoint]
    trail: list[TrailNode]
    sourceIndependence: SourceIndependence
    evidence: EvidenceGroups
    learning: Learning
    guidance: GuidanceBlock
    yourPart: YourPart
    checklist: EvidenceChecklist
