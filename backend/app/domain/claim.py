from typing import Literal

from pydantic import BaseModel

ClaimType = Literal[
    "event_attribution",
    "quote_attribution",
    "identity_attribute",
    "claim_about_media",
    "rumor",
    "opinion",
    "recommendation",
    "unclear",
]


class StructuredClaim(BaseModel):
    """A representation of what the user is claiming.

    Deliberately has no assessment field: Phase B does not know (or decide)
    whether the claim is true, false, or misleading.
    """

    claim: str
    entities: list[str]
    location: str | None = None
    event: str | None = None
    temporal_reference: str | None = None
    claim_type: ClaimType
