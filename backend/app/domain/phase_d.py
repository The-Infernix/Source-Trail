from typing import Literal

from pydantic import BaseModel

from app.domain.context import SourceContext
from app.domain.relationship import SourceRelationship
from app.domain.source import Source, SourceGroup

TrailKind = Literal[
    "origin", "article", "social", "viral", "factcheck", "event", "source"
]


class TrailNode(BaseModel):
    """A node in the source trail.

    Only sources that were matched and connected (with evidence) belong on
    the trail; raw candidates never appear here.
    """

    id: str
    label: str
    kind: TrailKind
    url: str | None = None
    domain: str | None = None
    published: str | None = None
    source_id: str | None = None
    context: SourceContext | None = None
    perceptual_hash: str = ""


class TrailEdge(SourceRelationship):
    """A relationship on the trail. Inherits the evidence contract."""


class SourceTrail(BaseModel):
    nodes: list[TrailNode] = []
    edges: list[TrailEdge] = []
    groups: list[SourceGroup] = []


class PhaseDOutput(BaseModel):
    """Phase D result: how the discovered sources are connected.

    Reconstructs the provenance trail. No verdict and no context assessment.
    """

    trail: SourceTrail
    normalized_sources: list[Source] = []
    observations: list[str] = []
