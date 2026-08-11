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


class PostNode(BaseModel):
    name: str
    note: str


class SourceIndependence(BaseModel):
    conclusion: str
    posts: list[PostNode]


class Learning(BaseModel):
    whatHappened: str
    whyMisleading: str
    techniques: list[str]
    takeaway: str
    nextTime: str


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
    summary: str
    originalSource: ContextBlock
    currentContext: ContextBlock
    changes: list[ContextPoint]
    trail: list[TrailNode]
    sourceIndependence: SourceIndependence
    evidence: EvidenceGroups
    learning: Learning
