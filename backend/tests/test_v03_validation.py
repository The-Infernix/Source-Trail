"""v0.3 validation: real A->G -> mapper -> frontend contract, four UI states.

Exercises the full deterministic pipeline end to end (claim extraction ->
source discovery -> trail -> context -> verification -> guidance -> mapper) and
asserts the four UI-relevant behaviors from the v0.3 acceptance criteria:

- changed (case_001):         Your Part + Independence Lens + Evidence Checkmarks
- benign image (case_010):    no false alarm
- benign text  (case_011):    no false alarm
- insufficient-origin:        does not pretend context was compared

This is the real E2E boundary short of a browser: the same RealRunOutput the
API seam maps is produced here from the deterministic golden-case providers, so
the contract the frontend renders is exercised for every state.
"""

import pytest

from app.adapters.golden_case_search_provider import GoldenCaseSearchProvider
from app.datasets.golden_case_loader import GoldenCaseLoader
from app.domain.media import MediaIdentity, extract_archive_reference
from app.domain.phase_b import PhaseBOutput
from app.domain.phase_c_args import PhaseCArgs
from app.domain.phase_d_args import PhaseDArgs
from app.domain.phase_e_args import PhaseEArgs
from app.domain.phase_f_args import PhaseFArgs
from app.domain.phase_g_args import PhaseGArgs
from app.engine.harness import EngineHarness
from app.engine.real_run import RealRunOutput
from app.services.claim_extractor import extract_claim
from app.services.input_service import normalize_input
from app.services.investigation_mapper import map_run_to_investigation
from app.services.phase_c_pipeline import run as run_phase_c
from app.services.phase_d_pipeline import run as run_phase_d
from app.services.phase_e_pipeline import run as run_phase_e
from app.services.phase_f_pipeline import run as run_phase_f
from app.services.phase_g_pipeline import run as run_phase_g

CHANGED_ACTION = "Open the earliest verified version in the trail"
CONSISTENT_ACTION = "Check the claim's facts against an independent source"
INSUFFICIENT_ACTION = "Look for where this media first appeared"


def _run_case(case_id: str) -> RealRunOutput:
    """Run the full A->G pipeline for a golden case, deterministically."""
    loader = GoldenCaseLoader()
    case = loader.load(case_id)
    raw = EngineHarness().build_raw_input(case)
    normalized = normalize_input(raw)
    claim = extract_claim(normalized)
    phase_b = PhaseBOutput(structured_claim=claim, claims=[claim.claim])

    phase_c = run_phase_c(
        PhaseCArgs(phase_b_output=phase_b),
        search_provider=GoldenCaseSearchProvider(case),
    )

    media_url = (
        raw.content if raw.content.startswith("http") else normalized.visual_reference
    )
    input_media = None
    if media_url:
        input_media = MediaIdentity(
            media_kind="image" if raw.type in ("image", "screenshot") else "text",
            media_url=media_url,
            archive_reference=extract_archive_reference(media_url),
        )

    phase_d = run_phase_d(
        PhaseDArgs(
            phase_b_output=phase_b,
            phase_c_output=phase_c,
            input_media=input_media,
        )
    )
    phase_e = run_phase_e(PhaseEArgs(phase_b_output=phase_b, phase_d_output=phase_d))
    phase_f = run_phase_f(PhaseFArgs(phase_d_output=phase_d, phase_e_output=phase_e))
    phase_g = run_phase_g(
        PhaseGArgs(
            phase_b_output=phase_b,
            phase_d_output=phase_d,
            phase_e_output=phase_e,
            phase_f_output=phase_f,
        )
    )

    return RealRunOutput(
        raw=raw,
        normalized=normalized,
        structured_claim=claim,
        phase_c=phase_c,
        image_matches=[],
        phase_d=phase_d,
        phase_e=phase_e,
        phase_f=phase_f,
        phase_g=phase_g,
        notes=[],
    )


def _insufficient_run() -> RealRunOutput:
    """Derive the insufficient-origin state from case_001's pipeline output.

    No reliable provenance: the earliest verified version is not established,
    so the context comparison and verification produce nothing. The engine is
    not asked to pretend a comparison happened.
    """
    run = _run_case("case_001")
    run.phase_e.origin_found = False
    run.phase_e.comparisons = []
    run.phase_f.findings = []
    run.phase_g = run_phase_g(
        PhaseGArgs(
            phase_b_output=PhaseBOutput(
                structured_claim=run.structured_claim,
                claims=[run.structured_claim.claim],
            ),
            phase_d_output=run.phase_d,
            phase_e_output=run.phase_e,
            phase_f_output=run.phase_f,
        )
    )
    return run


def _new_block_texts(result) -> str:
    """User-facing copy of the new blocks (basis is a code-level traceability
    reference like "E origin_found=False", so it is excluded from the
    natural-language guard; its correctness is asserted separately)."""
    return " ".join(
        [
            result.yourPart.headline,
            result.yourPart.why,
            result.sourceIndependence.conclusion,
            *[i.text for i in result.checklist.verified],
            *[i.text for i in result.checklist.notVerified],
        ]
    ).lower()


def _assert_no_verdict(result):
    assert result.assessment == "NO_VERDICT"
    joined = _new_block_texts(result)
    assert "false" not in joined
    assert "fake" not in joined
    assert "untrustworthy" not in joined


def test_changed_state_renders_your_part_lens_and_checklist():
    result = map_run_to_investigation(_run_case("case_001"))

    assert result.contextStatus == "COMPARED"
    assert result.changes

    assert result.yourPart.headline == CHANGED_ACTION
    assert result.yourPart.basis.startswith("F finding")
    assert result.yourPart.linksTo

    assert result.checklist.verified
    assert all(item.verified and item.evidence for item in result.checklist.verified)

    lens = result.sourceIndependence
    assert lens.sources and lens.publishers and lens.groups
    # v0.5 Independence 2.0: conclusion also states the reporting-lineage
    # count and reworded "found across" -> "across ... reporting lineage(s)".
    assert "reporting lineage(s)" in lens.conclusion
    assert lens.lineageCount >= 1
    assert lens.independentGroupCount == len(lens.groups)

    _assert_no_verdict(result)


@pytest.mark.parametrize("case_id", ["case_010", "case_011"])
def test_benign_case_does_not_false_alarm(case_id):
    result = map_run_to_investigation(_run_case(case_id))

    assert result.contextStatus == "COMPARED"
    assert result.changes == []

    assert result.yourPart.headline == CONSISTENT_ACTION
    assert result.yourPart.basis == "E: 0 dimension changes"
    assert result.yourPart.linksTo == "Verify"

    assert len(result.checklist.verified) == 1
    item = result.checklist.verified[0]
    assert "matches the earliest version" in item.text
    assert item.evidence
    assert any(
        "does not verify the claim" in i.text for i in result.checklist.notVerified
    )

    assert result.sourceIndependence.groups == []
    assert "no independent corroboration was needed" in result.sourceIndependence.conclusion

    _assert_no_verdict(result)


def test_benign_image_trail_is_grounded_in_its_own_case():
    """Regression guard for the golden-provider leak: case_010's trail must
    describe the Messi/Yamal photo, never case_001's Oso rescue dog."""
    result = map_run_to_investigation(_run_case("case_010"))
    labels = [n.label for n in result.trail] + [
        s.name for s in result.sourceIndependence.sources
    ]
    joined = " ".join(labels).lower()
    assert "oso" not in joined and "tryon" not in joined
    assert any(word in joined for word in ("messi", "yamal", "charity", "barcelona"))


def test_insufficient_origin_does_not_pretend_context_was_compared():
    result = map_run_to_investigation(_insufficient_run())

    assert result.contextStatus == "INSUFFICIENT"
    assert result.changes == []

    assert result.yourPart.headline == INSUFFICIENT_ACTION
    assert result.yourPart.basis == "E origin_found=False"
    assert result.yourPart.linksTo == "Trace"

    assert result.checklist.verified == []
    assert result.checklist.notVerified
    assert all(not item.verified for item in result.checklist.notVerified)

    assert result.sourceIndependence.groups == []
    assert "no source could be verified as the same media" in (
        result.sourceIndependence.conclusion
    )

    assert "No reliable origin" in result.summary
    assert "do not establish provenance" in result.summary
    assert "no reliable earlier version" in result.learning.whatHappened

    _assert_no_verdict(result)
