from typing import Literal

from pydantic import BaseModel

RelationshipType = Literal[
    "ORIGINAL_MEDIA",
    "SAME_MEDIA",
    "DERIVED_FROM",
    "REPOST_OF",
    "REPORTS_ON",
    "REFERENCES",
    "SYNDICATED_FROM",
    "CONTRADICTS",
    "CLAIMS",
]


class SourceRelationship(BaseModel):
    """An edge between two trail nodes.

    Never emitted without explicit, reviewable `evidence`. A model saying two
    articles are "probably related" is not enough to create a trail edge.
    """

    from_id: str
    to_id: str
    relationship: RelationshipType
    confidence: float = 0.0
    evidence: list[str] = []
