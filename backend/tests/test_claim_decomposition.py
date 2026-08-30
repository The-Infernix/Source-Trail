"""Tests for claim decomposition into atomic, independently investigable parts."""

from app.domain.claim import StructuredClaim
from app.services.claim_decomposition import decompose_claim
from app.services.claim_extractor import extract_claim
from app.services.input_service import RawInput, normalize_input


def _claim(text: str, input_type: str = "text") -> StructuredClaim:
    return extract_claim(
        normalize_input(RawInput(type=input_type, content=text))
    )


def test_extract_claim_populates_components():
    claim = _claim(
        "This image shows today's earthquake in Turkey with rescuers at work."
    )
    dims = {c.dimension for c in claim.components}
    assert {"image_identity", "location", "date", "event", "attribution"} <= dims
    by_dim = {c.dimension: c for c in claim.components}
    assert by_dim["location"].value == "Turkey"
    assert by_dim["location"].status == "asserted"
    assert by_dim["event"].value == "earthquake"
    assert by_dim["event"].status == "asserted"
    assert by_dim["attribution"].status == "unknown"
    assert by_dim["people"].status == "unknown"


def test_decomposition_never_asserts_truth():
    claim = _claim(
        "This image shows today's earthquake in Turkey with rescuers at work."
    )
    for comp in claim.components:
        assert comp.status in ("asserted", "implicit", "unknown")
        assert "true" not in comp.value.lower()
        assert "false" not in comp.value.lower()


def test_missing_dimensions_stay_unknown_not_guessed():
    claim = _claim("Earthquake.")
    by_dim = {c.dimension: c for c in claim.components}
    assert by_dim["date"].status == "unknown"
    assert by_dim["location"].status == "unknown"
    assert by_dim["event"].value == "earthquake"


def test_image_identity_appears_for_image_input():
    claim = _claim("A disaster rescue scene", input_type="image")
    by_dim = {c.dimension: c for c in claim.components}
    assert by_dim["image_identity"].status == "asserted"


def test_person_and_organization_components():
    claim = _claim(
        "UNICEF reported that this photo shows the aftermath of the hurricane."
    )
    by_dim = {c.dimension: c for c in claim.components}
    assert by_dim["organization"].status == "asserted"
    assert by_dim["organization"].value == "UNICEF"


def test_decompose_claim_is_idempotent_transform_of_extraction():
    claim = _claim(
        "This image shows today's earthquake in Turkey with rescuers at work."
    )
    rebuilt = decompose_claim(claim, "text")
    assert [(c.dimension, c.value, c.status) for c in rebuilt] == [
        (c.dimension, c.value, c.status) for c in claim.components
    ]
