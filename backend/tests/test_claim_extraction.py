from app.services.claim_extractor import extract_claim
from app.services.input_service import RawInput, normalize_input

TRYON_CLAIM = (
    "This rescue dog worked all night and saved 10 lives in the Turkey earthquake."
)


# --- Phase A: input normalization ---


def test_phase_a_normalizes_text():
    normalized = normalize_input(
        RawInput(
            type="text",
            content="  This rescue dog worked all night and saved 10 lives in the Turkey earthquake.  ",
        )
    )
    assert normalized.type == "text"
    assert normalized.content == TRYON_CLAIM
    assert normalized.extracted_text == TRYON_CLAIM


def test_phase_a_normalizes_golden_image_case():
    raw = RawInput(
        type="image",
        content=(
            "https://pictures.reuters.com/archive/"
            "USA-MUDSLIDE-WASHINGTONSTATE-GM1EA3V0CJ301.html"
        ),
        extracted_text=TRYON_CLAIM,
        metadata={"claimed_date": "2023-02-06"},
    )
    normalized = normalize_input(raw)
    assert normalized.type == "image"
    assert normalized.visual_reference == raw.content
    assert normalized.extracted_text == TRYON_CLAIM


def test_phase_a_rejects_blank_text():
    try:
        normalize_input(RawInput(type="text", content="   "))
    except ValueError:
        return
    raise AssertionError("blank text content should raise ValueError")


# --- Phase B: claim extraction ---


def test_phase_b_extracts_tryon_claim():
    normalized = normalize_input(RawInput(type="text", content=TRYON_CLAIM))
    claim = extract_claim(normalized)
    assert claim.location == "Turkey"
    assert "earthquake" in claim.entities
    assert "rescue dog" in claim.entities
    assert "10 lives" in claim.entities
    assert claim.event == "earthquake"
    assert claim.claim_type == "event_attribution"


def test_phase_b_uses_claimed_date_when_text_has_no_date():
    normalized = normalize_input(
        RawInput(
            type="text",
            content=TRYON_CLAIM,
            metadata={"claimed_date": "2023-02-06"},
        )
    )
    claim = extract_claim(normalized)
    assert claim.temporal_reference == "2023-02-06"


def test_phase_b_extracts_explicit_year():
    normalized = normalize_input(
        RawInput(type="text", content="A flood in 2019 destroyed homes in Brazil.")
    )
    claim = extract_claim(normalized)
    assert claim.temporal_reference == "2019"
    assert claim.location == "Brazil"
    assert claim.event == "flood"


def test_phase_b_does_not_assess_truth():
    normalized = normalize_input(RawInput(type="text", content=TRYON_CLAIM))
    claim = extract_claim(normalized)
    assert "assessment" not in claim.model_dump()


def test_phase_b_extracts_quoted_attribution():
    normalized = normalize_input(
        RawInput(
            type="text",
            content=(
                "'Ask not what your country can do for you - ask what you can do "
                "for your country.' - John F. Kennedy, inaugural address, "
                "January 20, 1961."
            ),
        )
    )
    claim = extract_claim(normalized)
    assert claim.claim_type == "quote_attribution"
    assert claim.event == "inauguration"
    assert claim.location == "Washington, D.C."
    assert claim.temporal_reference == "1961-01-20"
    assert "John F. Kennedy" in claim.entities


def test_phase_b_infers_identity_attribute():
    normalized = normalize_input(
        RawInput(
            type="text",
            content=(
                "Austin Tucker who was shot and killed trying to breach "
                "Mar-a-Lago with a gun this morning has been discovered to be "
                "trans after uncovering his social media accounts which have "
                "since been deleted."
            ),
        )
    )
    claim = extract_claim(normalized)
    assert claim.claim_type == "identity_attribute"
    assert claim.event == "breach shooting"
    assert claim.location == "Palm Beach"
    assert "Austin Tucker" in claim.entities
    assert "Mar-a-Lago" in claim.entities
    assert "transgender" in claim.entities


def test_phase_b_parses_month_name_date():
    normalized = normalize_input(
        RawInput(
            type="text",
            content=(
                "The charity calendar photoshoot at Camp Nou took place in "
                "July 2026."
            ),
        )
    )
    claim = extract_claim(normalized)
    assert claim.temporal_reference == "2026-07"
    assert claim.location == "Barcelona"
    assert claim.event == "charity calendar photoshoot"
    assert "FC Barcelona" in claim.entities


def test_phase_b_detects_identity_language_without_quote():
    normalized = normalize_input(
        RawInput(
            type="text",
            content=(
                "The referee who asked Lionel Messi for a photo at the World Cup "
                "is actually a trans man, the posts claim."
            ),
        )
    )
    claim = extract_claim(normalized)
    assert claim.claim_type == "identity_attribute"
    assert claim.event == "World Cup"
    assert "Lionel Messi" in claim.entities
    assert "referee" in claim.entities
