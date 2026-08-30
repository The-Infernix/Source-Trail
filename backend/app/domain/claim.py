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

ClaimComponentDimension = Literal[
    "image_identity",
    "location",
    "date",
    "event",
    "attribution",
    "people",
    "organization",
    "narrative",
]

ClaimComponentStatus = Literal["asserted", "implicit", "unknown"]


class ClaimComponent(BaseModel):
    """One atomic, independently investigable part of a claim.

    A complex claim ("this image shows today's earthquake in Turkey") is not
    one boolean. Decomposing it into dimensions lets the user (and later
    phases) investigate each part separately. `status` says whether the claim
    explicitly asserts a value for this dimension, implies one, or leaves it
    unstated — never whether the value is true or false.
    """

    id: str
    dimension: ClaimComponentDimension
    label: str
    value: str
    status: ClaimComponentStatus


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
    components: list[ClaimComponent] = []
    searchable: bool = True
