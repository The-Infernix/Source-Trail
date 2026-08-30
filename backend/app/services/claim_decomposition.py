"""Decompose a StructuredClaim into atomic, independently investigable parts.

A complex claim ("this image shows today's earthquake in Turkey") is not one
boolean. Claim decomposition splits it into dimensions — image identity,
location, date, event, attribution, people, organizations — each of which can
be investigated on its own. This is a pure, deterministic transform of what
Phase B already extracted: it never adds facts, it only organizes them.

`status` records whether the claim asserts a value for the dimension
("asserted"), implies one from context ("implicit"), or leaves it unstated
("unknown"). It says nothing about truth.
"""

import re

from app.domain.claim import ClaimComponent, ClaimComponentStatus, StructuredClaim
from app.services.input_service import InputType

_COMPONENT_LABELS = {
    "image_identity": "Image identity",
    "location": "Location",
    "date": "Date",
    "event": "Event",
    "attribution": "Attribution",
    "people": "People",
    "organization": "Organization",
    "narrative": "Narrative",
}

_IMAGE_HINT_RE = re.compile(
    r"\b(photo|photograph|picture|image|screenshot|video|footage|clip)\b",
    re.IGNORECASE,
)

# Curated names the rule-based extractor can surface as entities today. Claim
# entities are matched against these to label People vs Organization
# components; anything else stays "unknown" rather than guessed.
_PERSON_CANDIDATES = {
    "Hillary Clinton",
    "Donald Trump",
    "John F. Kennedy",
    "Nelson Mandela",
    "Lionel Messi",
    "Lamine Yamal",
    "Austin Tucker",
}

_ORGANIZATION_CANDIDATES = {"UNICEF", "FIFA", "FC Barcelona"}


def _component(
    index: int,
    dimension: str,
    value: str,
    status: ClaimComponentStatus,
) -> ClaimComponent:
    return ClaimComponent(
        id=f"comp_{index:02d}",
        dimension=dimension,
        label=_COMPONENT_LABELS.get(dimension, dimension.replace("_", " ").title()),
        value=value,
        status=status,
    )


def decompose_claim(
    claim: StructuredClaim,
    input_type: InputType = "text",
) -> list[ClaimComponent]:
    """Split an already-extracted claim into its atomic components.

    Every component derives only from the structured claim fields plus the
    input kind — no new evidence is introduced here.
    """
    components: list[ClaimComponent] = []

    media_present = input_type in ("image", "screenshot") or bool(
        claim.claim and _IMAGE_HINT_RE.search(claim.claim)
    )
    if media_present:
        components.append(
            _component(
                len(components),
                "image_identity",
                "the media is claimed to show the subject of the claim",
                "asserted",
            )
        )

    components.append(
        _component(
            len(components),
            "location",
            claim.location or "unknown",
            "asserted" if claim.location else "unknown",
        )
    )

    components.append(
        _component(
            len(components),
            "date",
            claim.temporal_reference or "unknown",
            "asserted" if claim.temporal_reference else "unknown",
        )
    )

    components.append(
        _component(
            len(components),
            "event",
            claim.event or "unknown",
            "asserted" if claim.event else "unknown",
        )
    )

    attribution = next(
        (e for e in claim.entities if e in _PERSON_CANDIDATES), "unknown"
    )
    components.append(
        _component(
            len(components),
            "attribution",
            attribution,
            "asserted" if attribution != "unknown" else "unknown",
        )
    )

    people = [e for e in claim.entities if e in _PERSON_CANDIDATES]
    components.append(
        _component(
            len(components),
            "people",
            ", ".join(people) if people else "unknown",
            "asserted" if people else "unknown",
        )
    )

    orgs = [e for e in claim.entities if e in _ORGANIZATION_CANDIDATES]
    components.append(
        _component(
            len(components),
            "organization",
            ", ".join(orgs) if orgs else "unknown",
            "asserted" if orgs else "unknown",
        )
    )

    return components
