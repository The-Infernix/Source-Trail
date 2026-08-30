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

# Richer drift semantics than the original three-value set. "changed" keeps
# the original broad meaning; the rest record the specific drift a dimension
# showed so the UI can render "same / changed / missing / added / conflicting /
# unknown" instead of collapsing everything to changed.
ChangeType = Literal[
    "same",
    "changed",
    "missing",
    "added",
    "conflicting",
    "unknown",
    "reframing",
]
TrailKind = Literal["origin", "article", "social", "viral"]
InputType = Literal["text", "image", "screenshot", "url"]

ClaimComponentStatus = Literal["asserted", "implicit", "unknown"]


class ClaimComponent(BaseModel):
    """One atomic, independently investigable part of the claim.

    A complex claim is decomposed into dimensions (image identity, location,
    date, event, attribution, people, organization) so the user can inspect
    and investigate each part on its own. ``status`` records whether the claim
    asserts a value for this dimension, implies one, or leaves it unstated —
    never whether the value is true or false.
    """

    id: str
    dimension: str
    label: str
    value: str
    status: ClaimComponentStatus


class GraphNode(BaseModel):
    """A node in the evidence graph (one provenance stop or the claim event)."""

    id: str
    label: str
    kind: str
    detail: str | None = None
    url: str | None = None
    domain: str | None = None
    published: str | None = None
    current: bool = False


class GraphEdge(BaseModel):
    """A relationship between two evidence-graph nodes.

    ``evidence`` lists the exact observations (hash match, quote overlap,
    claimed date, ...) that justify the edge, so every connection is
    reviewable.
    """

    from_id: str
    to_id: str
    relationship: str
    label: str | None = None
    confidence: float = 0.0
    evidence: list[str] = []


class EvidenceGraph(BaseModel):
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []


class SearchTransparency(BaseModel):
    """How the engine searched, so the user can inspect and learn from it."""

    queries: list[str] = []
    providers: list[str] = []
    notes: list[str] = []
    sourceCount: int = 0
    imageMatchCount: int = 0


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
    # Optional graph identity added in the v0.4 contract: present when the
    # investigation ran on the graph-enabled mapper. Kept optional so older
    # persisted payloads stay valid.
    id: str | None = None
    url: str | None = None
    published: str | None = None
    domain: str | None = None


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
    url: str | None = None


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
    """The Independence Lens (Level 1-3) + reporting lineages (Level 4).

    Sources != Publishers != Reporting Lineages != Independent evidence
    groups. The lens makes it visible that several websites repeating the
    same source are not several confirmations, and that several articles
    repeating the same underlying report are not several independent
    investigations.
    """

    conclusion: str
    sources: list[LensSource] = []
    publishers: list[LensPublisher] = []
    groups: list[IndependentGroup] = []
    # v0.5 Independence 2.0: reporting lineages (Level 4) + the tree that
    # renders them. Optional for backward compatibility.
    lineageCount: int = 0
    independentGroupCount: int = 0
    lineages: list[ReportingLineage] = []
    lineageGraph: list[LineageNode] = []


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


# ---------------------------------------------------------------------------
# Phase 2 — Evidence Intelligence
# ---------------------------------------------------------------------------

# EvidenceObject type vocabulary (mapped from engine kinds).
EvidenceType = Literal[
    "IMAGE",
    "TEXT",
    "ARTICLE",
    "SOCIAL_POST",
    "VIDEO",
    "SOURCE",
    "CLAIM",
    "CLAIM_COMPONENT",
    "EVENT",
    "LOCATION",
    "PERSON",
    "ORGANIZATION",
]

# Relationship vocabulary for first-class evidence relationships.
EvidenceRelationship = Literal[
    "SUPPORTS",
    "CONFLICTS",
    "DERIVED_FROM",
    "COPIED_FROM",
    "SIMILAR_TO",
    "REFERENCES",
    "PUBLISHED_BY",
    "REPOSTED_AS",
    "CONTEXT_CHANGED",
    "TEMPORALLY_PRECEDES",
]

# How a finding was produced. "OBSERVED" is directly seen (provider output,
# extracted text); "REPORTED" is what a source says; "DERIVED" follows from
# comparing observed data; "INFERRED" is a cautious reading; "UNKNOWN" means
# we have no basis.
EvidenceLevel = Literal["OBSERVED", "DERIVED", "REPORTED", "INFERRED", "UNKNOWN"]


class EvidenceObject(BaseModel):
    """A first-class piece of evidence with its relationships and provenance.

    This is the normalized representation the DNA, lineage and narrative
    layers reason about. Nothing here is a truth probability: relationships
    and observations describe *what was found and how things connect*.
    """

    id: str
    type: EvidenceType
    source: str | None = None
    timestamp: str | None = None
    content: str | None = None
    relationship: str | None = None
    provenance: list[str] = []
    observations: list[str] = []
    context: list[str] = []
    supporting: list[str] = []
    conflicting: list[str] = []
    uncertainty: list[str] = []
    retrieved_at: str | None = None
    provider: str | None = None
    perceptual_hash: str | None = None
    similarity: float | None = None
    cached: bool = False


class DnaDimension(BaseModel):
    """One Evidence DNA dimension — a *contextual alignment*, never truth."""

    key: str
    label: str
    alignment: float | None = None
    level: EvidenceLevel
    outcome: str
    observation: str
    comparison: str | None = None
    uncertainty: str | None = None
    evidence: list[str] = []


class EvidenceDna(BaseModel):
    """The DNA of one evidence object: per-dimension alignments + explanation."""

    node_id: str
    label: str
    dimensions: list[DnaDimension] = []


class LineageNode(BaseModel):
    """One node in the reporting-lineage tree, fully inspectable."""

    id: str
    label: str
    kind: str  # "origin" | "publisher" | "source"
    publisher: str | None = None
    url: str | None = None
    published: str | None = None
    retrieved_at: str | None = None
    source_type: str | None = None
    relationship: str | None = None
    parent_id: str | None = None
    evidence_contribution: str | None = None
    independent: bool = False


class ReportingLineage(BaseModel):
    """Sources that ultimately derive from the same underlying reporting.

    Repeated copies of one original report are one lineage, not several
    independent confirmations. ``root`` names the origin the lineage traces
    back to (or "unattributed" when no shared origin was found).
    """

    id: str
    root: str
    publisherCount: int = 0
    sourceCount: int = 0
    independent: bool = False
    note: str | None = None


class NarrativeStage(BaseModel):
    """One chronological stage in the media's narrative mutation trail.

    Each stage is a real dated trail node with a caption/context — the
    mutation is derived from observed captions, never judged as deceptive.
    """

    index: int
    date: str | None = None
    label: str
    caption: str | None = None
    claim: str | None = None
    source: str | None = None
    published: str | None = None
    media: str | None = None
    changes: list[str] = []


class CounterEvidenceItem(BaseModel):
    """A thing that could reasonably change the current investigation.

    These are search targets derived from this investigation's actual gaps —
    what the user should look for — not fabricated findings. The purpose is
    to identify evidence that could change the trail, not to "prove a model
    wrong".
    """

    id: str
    title: str
    why: str
    basis: str


class EvidenceIntelligence(BaseModel):
    """The Phase 2 evidence-intelligence block of the investigation contract.

    Everything here is derived from the real A->F observations and is always
    optional so older persisted payloads remain valid.
    """

    objects: list[EvidenceObject] = []
    dna: list[EvidenceDna] = []
    narrative: list[NarrativeStage] = []
    counterEvidence: list[CounterEvidenceItem] = []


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
    # v0.4 graph-aware additions. Optional so sessions persisted against the
    # flat contract (and any older payload) still validate.
    claimComponents: list[ClaimComponent] = []
    graph: EvidenceGraph | None = None
    search: SearchTransparency | None = None
    # v0.5 Evidence Intelligence additions.
    intelligence: EvidenceIntelligence | None = None
