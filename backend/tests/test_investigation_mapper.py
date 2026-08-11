"""Tests for the A->F -> Investigation mapper and the real-mode API path.

`build_synthetic_run()` builds a fully-formed RealRunOutput without touching the
network, so the mapper and the API seam can be tested deterministically.
"""

from app.domain.claim import StructuredClaim
from app.domain.context import SourceContext
from app.domain.media import MediaIdentity
from app.domain.phase_c import PhaseCOutput
from app.domain.phase_d import PhaseDOutput, SourceTrail, TrailEdge, TrailNode
from app.domain.phase_e import (
    ContextComparison,
    ContextPair,
    PhaseEOutput,
)
from app.domain.phase_f import PhaseFOutput
from app.domain.source import Source
from app.domain.verification_result import (
    EvidenceItem,
    VerificationFinding,
)
from app.engine.real_run import RealRunOutput
from app.services.claim_extractor import extract_claim
from app.services.input_service import NormalizedInput, RawInput, normalize_input

ORIGIN_URL = "https://pictures.reuters.com/archive/GM1EA3V0CJ301"


def _normalized() -> tuple[RawInput, NormalizedInput]:
    raw = RawInput(
        type="text",
        content=(
            "This photo shows the rescue dog Tryon working after the Oso "
            "mudslide in 2014. Share this so everyone knows!"
        ),
    )
    return raw, normalize_input(raw)


def build_synthetic_run() -> RealRunOutput:
    raw, normalized = _normalized()
    claim = extract_claim(normalized)

    origin_context = SourceContext(
        date="2014-03-31",
        location="Oso, Washington, United States",
        event="mudslide",
        caption="Rescue dog Tryon after the Oso mudslide",
        publisher="Reuters Pictures",
    )

    origin = TrailNode(
        id="src_0001",
        label="Reuters archive photo",
        kind="origin",
        url=ORIGIN_URL,
        domain="pictures.reuters.com",
        published="2014-03-31",
        source_id="src_0001",
        context=origin_context,
    )
    factcheck = TrailNode(
        id="src_0002",
        label="Lead Stories fact check",
        kind="factcheck",
        url="https://leadstories.com/fact-check.html",
        domain="leadstories.com",
        published="2023-02-06",
        source_id="src_0002",
    )
    current = TrailNode(
        id="src_current",
        label="Viral social-media post",
        kind="social",
        domain="social-media",
        published=claim.temporal_reference,
        source_id="src_current",
        context=SourceContext(
            date=claim.temporal_reference,
            location=claim.location,
            event=claim.event,
            caption=claim.claim,
            publisher="Viral social-media post",
        ),
    )
    event_node = TrailNode(id="evt_claim", label="mudslide", kind="event")

    sources = [
        Source(
            id="src_0001",
            url=ORIGIN_URL,
            canonical_url=ORIGIN_URL,
            domain="pictures.reuters.com",
            title="Reuters archive photo",
            published="2014-03-31",
            role="origin",
        ),
        Source(
            id="src_0002",
            url="https://leadstories.com/fact-check.html",
            canonical_url="https://leadstories.com/fact-check.html",
            domain="leadstories.com",
            title="Lead Stories fact check",
            published="2023-02-06",
            role="factcheck",
        ),
    ]

    phase_c = PhaseCOutput(structured_claim=claim, queries=[claim.claim], sources=[])

    phase_d = PhaseDOutput(
        trail=SourceTrail(
            nodes=[current, origin, factcheck, event_node],
            edges=[
                TrailEdge(
                    from_id="src_current",
                    to_id="src_0001",
                    relationship="SAME_MEDIA",
                    confidence=0.99,
                    evidence=["shared perceptual hash"],
                )
            ],
            groups=[],
        ),
        normalized_sources=sources,
        observations=["Normalized 2 unique source(s)."],
    )

    phase_e = PhaseEOutput(
        original=ContextPair(
            label="Reuters archive photo",
            date="2014-03-31",
            location="Oso, Washington, United States",
            event="mudslide",
            caption="Rescue dog Tryon after the Oso mudslide",
            publisher="Reuters Pictures",
        ),
        current=ContextPair(
            label="Viral social-media post",
            date="2026-08-11",
            location="Turkey",
            event="earthquake",
            caption="This photo shows the rescue dog after the Turkey earthquake.",
            publisher="Viral social-media post",
        ),
        comparisons=[
            ContextComparison(
                dimension="Event",
                original="mudslide",
                current="earthquake",
                change_type="reframing",
            ),
            ContextComparison(
                dimension="Location",
                original="Oso, Washington, United States",
                current="Turkey",
                change_type="reframing",
            ),
            ContextComparison(
                dimension="Date",
                original="2014-03-31",
                current="2026-08-11",
                change_type="reframing",
            ),
        ],
    )

    phase_f = PhaseFOutput(
        findings=[
            VerificationFinding(
                dimension="Event",
                original="mudslide",
                current="earthquake",
                change_type="reframing",
                evidence=[
                    EvidenceItem(
                        source_id="src_0001",
                        source_label="Reuters archive photo",
                        domain="pictures.reuters.com",
                        evidence_type="PRIMARY",
                        strength="STRONG",
                    ),
                    EvidenceItem(
                        source_id="src_0002",
                        source_label="Lead Stories fact check",
                        domain="leadstories.com",
                        evidence_type="SUPPORTING",
                        strength="MODERATE",
                    ),
                ],
                evidence_summary=(
                    "1 corroborating source(s); the current-side value is not "
                    "corroborated by any discovered source."
                ),
            )
        ],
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
        notes=[],
    )


def _benign_run() -> RealRunOutput:
    run = build_synthetic_run()
    run.phase_e.comparisons = [
        ContextComparison(
            dimension="Event",
            original="mudslide",
            current="mudslide",
            change_type="same",
        )
    ]
    run.phase_f.findings = []
    return run

from app.services.investigation_mapper import map_run_to_investigation


def test_map_keeps_phase_g_out_of_the_contract():
    result = map_run_to_investigation(build_synthetic_run())
    assert result.assessment == "NO_VERDICT"
    assert result.assessmentLabel == "Context investigation complete"
    assert "no verdict is issued" in result.summary.lower()


def test_map_copies_claim_and_entities():
    result = map_run_to_investigation(build_synthetic_run())
    run = build_synthetic_run()
    assert result.claim == run.structured_claim.claim
    assert result.entities == run.structured_claim.entities


def test_map_changes_from_phase_e_comparisons():
    result = map_run_to_investigation(build_synthetic_run())
    dims = {c.dimension for c in result.changes}
    assert dims == {"Event", "Location", "Date"}
    assert all(c.type == "changed" for c in result.changes)


def test_map_same_comparisons_are_excluded():
    result = map_run_to_investigation(_benign_run())
    assert result.changes == []


def test_map_trail_orders_earliest_first_and_current_last():
    result = map_run_to_investigation(build_synthetic_run())
    kinds = [n.kind for n in result.trail]
    assert kinds[0] == "origin"
    assert kinds[-1] == "viral"
    assert {k for k in kinds} <= {"origin", "article", "social", "viral"}


def test_map_evidence_is_bucketed_with_urls():
    result = map_run_to_investigation(build_synthetic_run())
    assert len(result.evidence.primary) == 1
    assert result.evidence.primary[0].title == "Reuters archive photo"
    assert result.evidence.primary[0].url == ORIGIN_URL
    assert len(result.evidence.supporting) == 1
    assert result.evidence.supporting[0].source == "leadstories.com"


def test_map_context_blocks_from_phase_e_pairs():
    result = map_run_to_investigation(build_synthetic_run())
    assert result.originalSource.date == "2014-03-31"
    assert result.originalSource.location == "Oso, Washington, United States"
    assert result.originalSource.source == "Reuters Pictures"
    assert result.currentContext.location == "Turkey"


def test_map_learning_is_neutral_and_technical():
    result = map_run_to_investigation(build_synthetic_run())
    assert "Reverse-image search" not in result.learning.techniques
    assert "do not declare the post false" in result.learning.whyMisleading
    assert result.learning.takeaway


def test_map_independence_is_grounded_in_trail():
    result = map_run_to_investigation(build_synthetic_run())
    assert "distinct domain" in result.sourceIndependence.conclusion
    assert len(result.sourceIndependence.posts) == 3


def test_map_handles_empty_pipeline_gracefully():
    run = _benign_run()
    run.phase_d.trail.nodes = []
    run.phase_d.normalized_sources = []
    run.phase_e.original = None
    run.phase_e.current = None
    result = map_run_to_investigation(run)
    assert result.trail == []
    assert result.changes == []
    assert result.originalSource.source == ""
    assert result.sourceIndependence.posts == []
