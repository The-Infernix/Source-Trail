from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

MediaType = Literal["text", "image", "screenshot", "url"]
EvidenceType = Literal["primary", "supporting", "conflicting"]


class CaseInput(BaseModel):
    """How the user encounters the case: the media type, the claim, and context."""

    media_type: MediaType
    claim: str
    media_url: str | None = None
    platform: list[str] = Field(default_factory=list)
    claimed_date: str | None = None


class OriginalContext(BaseModel):
    date: str | None = None
    source: str
    photographer: str | None = None
    location: str | None = None
    event: str
    caption: str
    context: str


class CurrentContext(BaseModel):
    date: str
    source: str
    location: str | None = None
    event: str
    caption: str
    context: str


class Expected(BaseModel):
    assessment: str
    original: OriginalContext
    current: CurrentContext
    changes: list[str]
    claim_discrepancy: str
    summary: str


class EvidenceItem(BaseModel):
    type: EvidenceType
    source: str
    date: str | None = None
    url: str
    supports: str


class ClaimExtractionExpectation(BaseModel):
    """Ground truth for Phase B. Asserted semantically, never sentence-exact."""

    claim: str
    entities: list[str] = Field(default_factory=list)
    date: str | None = None
    location: str | None = None
    event: str | None = None
    claim_type: str | None = None


class EnginePhases(BaseModel):
    a_input: dict[str, Any] = Field(default_factory=dict, alias="A_input")
    b_claim_extraction: ClaimExtractionExpectation | None = Field(
        default=None, alias="B_claim_extraction"
    )
    c_source_discovery: dict[str, Any] = Field(
        default_factory=dict, alias="C_source_discovery"
    )
    d_trace: dict[str, Any] = Field(default_factory=dict, alias="D_trace")
    e_context: dict[str, Any] = Field(default_factory=dict, alias="E_context")
    f_verify: dict[str, Any] = Field(default_factory=dict, alias="F_verify")
    g_result: dict[str, Any] = Field(default_factory=dict, alias="G_result")

    model_config = ConfigDict(populate_by_name=True)


class GoldenCase(BaseModel):
    """A validated golden-case fixture. Ground truth, never modified by the engine."""

    id: str
    title: str
    type: str
    tags: list[str] = Field(default_factory=list)
    status: str
    verified_by: list[str] = Field(default_factory=list)
    input: CaseInput
    expected: Expected
    evidence: list[EvidenceItem] = Field(default_factory=list)
    engine_phases: EnginePhases
