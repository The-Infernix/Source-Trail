"""Tests for the A->F -> Investigation mapper and the real-mode API path.

`build_synthetic_run()` builds a fully-formed RealRunOutput without touching the
network, so the mapper and the API seam can be tested deterministically.
"""

from app.domain.claim import StructuredClaim
from app.domain.context import SourceContext
from app.domain.image_search import ImageSearchResult
from app.domain.media import MediaIdentity
from app.domain.phase_c import PhaseCOutput
from app.domain.phase_d import PhaseDOutput, SourceTrail, TrailEdge, TrailNode
from app.domain.phase_e import (
    ContextComparison,
    ContextPair,
    PhaseEOutput,
)
from app.domain.phase_b import PhaseBOutput
from app.domain.phase_f import PhaseFOutput
from app.domain.phase_g_args import PhaseGArgs
from app.domain.source import CandidateSource, Source, SourceGroup
from app.domain.verification_result import (
    EvidenceItem,
    VerificationFinding,
)
from app.engine.real_run import RealRunOutput
from app.services.claim_extractor import extract_claim
from app.services.input_service import NormalizedInput, RawInput, normalize_input
from app.services.phase_g_pipeline import run as run_phase_g_pipeline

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
            source="Reuters Pictures",
            published="2014-03-31",
            role="origin",
        ),
        Source(
            id="src_0002",
            url="https://leadstories.com/fact-check.html",
            canonical_url="https://leadstories.com/fact-check.html",
            domain="leadstories.com",
            title="Lead Stories fact check",
            source="Lead Stories",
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
            groups=[
                SourceGroup(
                    id="group_001",
                    source_ids=["src_0001"],
                    relationship="same_publisher",
                    note="Sources from reuters",
                ),
                SourceGroup(
                    id="group_002",
                    source_ids=["src_0002"],
                    relationship="same_publisher",
                    note="Sources from lead stories",
                ),
            ],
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
        origin_found=True,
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
                        group_id="group_001",
                    ),
                    EvidenceItem(
                        source_id="src_0002",
                        source_label="Lead Stories fact check",
                        domain="leadstories.com",
                        evidence_type="SUPPORTING",
                        strength="MODERATE",
                        group_id="group_002",
                    ),
                ],
                evidence_summary=(
                    "1 corroborating source(s); the current-side value is not "
                    "corroborated by any discovered source."
                ),
            )
        ],
    )

    phase_b = PhaseBOutput(structured_claim=claim, claims=[claim.claim])
    phase_g = run_phase_g_pipeline(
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
    run.phase_g = run_phase_g_pipeline(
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

from app.services.investigation_mapper import map_run_to_investigation


def test_map_keeps_phase_g_out_of_the_contract():
    result = map_run_to_investigation(build_synthetic_run())
    assert result.assessment == "NO_VERDICT"
    assert result.assessmentLabel == "Context investigation complete"
    assert result.contextStatus == "COMPARED"
    assert "no verdict is issued" in result.summary.lower()


def test_map_guidance_carries_g_statements():
    result = map_run_to_investigation(build_synthetic_run())
    assert result.guidance.statements
    assert all(s.confidence in ("HIGH", "MODERATE", "LOW") for s in result.guidance.statements)
    assert all(s.basis for s in result.guidance.statements)
    assert result.guidance.guidedQuestion
    assert "for you to judge" in result.guidance.boundary.significance_is_yours


def test_map_guidance_reflects_benign_consistency():
    result = map_run_to_investigation(_benign_run())
    assert len(result.guidance.statements) == 1
    assert result.guidance.statements[0].kind == "context_consistent"
    assert result.changes == []


def test_map_copies_claim_and_entities():
    result = map_run_to_investigation(build_synthetic_run())
    run = build_synthetic_run()
    assert result.claim == run.structured_claim.claim
    assert result.entities == run.structured_claim.entities


def test_map_changes_from_phase_e_comparisons():
    result = map_run_to_investigation(build_synthetic_run())
    dims = {c.dimension for c in result.changes}
    assert dims == {"Event", "Location", "Date"}
    assert all(c.type == "reframing" for c in result.changes)


def test_map_preserves_rich_drift_types_instead_of_collapsing():
    run = build_synthetic_run()
    run.phase_e.comparisons = [
        ContextComparison(
            dimension="Caption", original="a", current="b", change_type="reframing"
        ),
        ContextComparison(
            dimension="Photographer",
            original="Rick Wilking",
            current="",
            change_type="missing",
        ),
        ContextComparison(
            dimension="Narrative",
            original="x",
            current="y",
            change_type="unknown",
        ),
    ]
    result = map_run_to_investigation(run)
    by_dim = {c.dimension: c.type for c in result.changes}
    assert by_dim["Caption"] == "reframing"
    assert by_dim["Photographer"] == "missing"
    assert by_dim["Narrative"] == "unknown"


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


def test_map_independence_is_the_three_level_lens():
    result = map_run_to_investigation(build_synthetic_run())
    lens = result.sourceIndependence
    assert len(lens.sources) == 2
    assert len(lens.publishers) == 2
    assert len(lens.groups) == 1
    assert lens.groups[0].publisher == "lead stories"
    assert lens.groups[0].evidenceTypes == ["SUPPORTING"]
    by_publisher = {p.publisher: p for p in lens.publishers}
    assert by_publisher["reuters"].independent is False
    assert by_publisher["lead stories"].independent is True
    # v0.5 Independence 2.0: the conclusion now also names the reporting
    # lineage count (Level 4) and dropped the old "found across" phrasing, so
    # sources/publishers/lineages/groups are all stated explicitly.
    assert "2 source(s) across 2 publisher(s) and 2 reporting lineage(s)" in lens.conclusion
    assert "only 1 independent evidence group(s)" in lens.conclusion
    assert lens.lineageCount == 2
    assert lens.independentGroupCount == 1
    assert len(lens.lineages) == 2
    assert len(lens.lineageGraph) >= 4


def test_map_independence_is_never_conflated_with_publisher_count():
    run = build_synthetic_run()
    run.phase_e.origin_found = False
    run.phase_e.comparisons = []
    run.phase_f.findings = []
    run.phase_g = run_phase_g_pipeline(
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
    result = map_run_to_investigation(run)
    assert len(result.sourceIndependence.sources) == 2
    assert len(result.sourceIndependence.publishers) == 2
    assert result.sourceIndependence.groups == []
    assert "no independent corroboration" in result.sourceIndependence.conclusion


def test_map_your_part_carries_the_g_single_action():
    result = map_run_to_investigation(build_synthetic_run())
    assert result.yourPart.headline == (
        "Open the earliest verified version in the trail"
    )
    assert result.yourPart.basis.startswith("F finding 'Event'")
    assert result.yourPart.linksTo == "Reuters archive photo"
    assert result.yourPart.why


def test_map_your_part_for_consistent_and_insufficient_shapes():
    benign = map_run_to_investigation(_benign_run())
    assert benign.yourPart.headline == (
        "Check the claim's facts against an independent source"
    )
    assert benign.yourPart.basis == "E: 0 dimension changes"
    assert benign.yourPart.linksTo == "Verify"

    run = build_synthetic_run()
    run.phase_e.origin_found = False
    run.phase_e.comparisons = []
    run.phase_f.findings = []
    run.phase_g = run_phase_g_pipeline(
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
    result = map_run_to_investigation(run)
    assert result.yourPart.headline == "Look for where this media first appeared"
    assert result.yourPart.basis == "E origin_found=False"


def test_map_checklist_verified_is_conservative():
    result = map_run_to_investigation(build_synthetic_run())
    assert result.checklist.verified
    assert all(item.verified for item in result.checklist.verified)
    assert all(item.evidence for item in result.checklist.verified)
    assert all(
        item.text.startswith("We verified the") for item in result.checklist.verified
    )


def test_map_checklist_consistent_and_insufficient_shapes():
    benign = map_run_to_investigation(_benign_run())
    assert len(benign.checklist.verified) == 1
    assert benign.checklist.verified[0].evidence == ["Reuters archive photo"]
    assert "does not verify the claim" in benign.checklist.notVerified[0].text

    run = build_synthetic_run()
    run.phase_e.origin_found = False
    run.phase_e.comparisons = []
    run.phase_f.findings = []
    run.phase_g = run_phase_g_pipeline(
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
    result = map_run_to_investigation(run)
    assert result.checklist.verified == []
    assert result.checklist.notVerified
    assert all(not item.verified for item in result.checklist.notVerified)


def test_map_checklist_finding_without_evidence_goes_to_not_verified():
    run = build_synthetic_run()
    run.phase_f.findings = [
        VerificationFinding(
            dimension="Location",
            original="Oso, Washington, United States",
            current="Turkey",
            change_type="reframing",
            evidence=[],
        )
    ]
    run.phase_g = run_phase_g_pipeline(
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
    result = map_run_to_investigation(run)
    assert result.checklist.verified == []
    assert any(
        "could not find evidence" in item.text for item in result.checklist.notVerified
    )


def test_map_new_blocks_never_say_false_or_fake():
    for run in (build_synthetic_run(), _benign_run()):
        result = map_run_to_investigation(run)
        texts = [result.yourPart.headline, result.yourPart.why, result.yourPart.basis]
        texts += result.sourceIndependence.conclusion
        texts += [item.text for item in result.checklist.verified]
        texts += [item.text for item in result.checklist.notVerified]
        joined = " ".join(texts).lower()
        assert "false" not in joined
        assert "fake" not in joined
        assert "untrustworthy" not in joined


def test_map_handles_empty_pipeline_gracefully():
    run = _benign_run()
    run.phase_d.trail.nodes = []
    run.phase_d.trail.groups = []
    run.phase_d.normalized_sources = []
    run.phase_e.original = None
    run.phase_e.current = None
    run.phase_e.origin_found = False
    result = map_run_to_investigation(run)
    assert result.trail == []
    assert result.changes == []
    assert result.contextStatus == "INSUFFICIENT"
    assert result.originalSource.source == ""
    assert result.sourceIndependence.sources == []
    assert result.sourceIndependence.publishers == []
    assert result.sourceIndependence.groups == []


def test_map_summary_notes_unidentifiable_media_when_nothing_was_found():
    run = build_synthetic_run()
    run.phase_e.origin_found = False
    run.phase_e.comparisons = []
    run.phase_e.original = ContextPair()
    run.phase_e.current = ContextPair()
    run.phase_d.normalized_sources = []
    result = map_run_to_investigation(run)
    assert result.contextStatus == "INSUFFICIENT"
    assert "could not be identified" in result.summary


def test_map_context_status_is_insufficient_without_reliable_origin():
    run = build_synthetic_run()
    run.phase_e.origin_found = False
    run.phase_e.comparisons = []
    run.phase_e.original = ContextPair()
    run.phase_e.current = ContextPair()
    result = map_run_to_investigation(run)
    assert result.contextStatus == "INSUFFICIENT"
    assert result.changes == []
    assert "No reliable origin" in result.summary
    assert "do not establish provenance" in result.summary
    assert "reliable earlier version" in result.learning.whatHappened


def test_map_emits_evidence_graph_with_nodes_and_edges():
    result = map_run_to_investigation(build_synthetic_run())
    assert result.graph is not None
    assert result.graph.nodes
    assert result.graph.edges
    ids = {n.id for n in result.graph.nodes}
    assert "src_current" in ids
    for edge in result.graph.edges:
        assert edge.from_id in ids
        assert edge.to_id in ids
        assert edge.relationship
        assert edge.label


def test_map_graph_marks_the_submitted_media_node_current():
    result = map_run_to_investigation(build_synthetic_run())
    current = next(n for n in result.graph.nodes if n.id == "src_current")
    assert current.current is True
    others = [n for n in result.graph.nodes if n.id != "src_current"]
    assert all(n.current is False for n in others)


def test_map_graph_preserves_url_and_published_for_evidence_panels():
    result = map_run_to_investigation(build_synthetic_run())
    origin = next(n for n in result.graph.nodes if n.id == "src_0001")
    assert origin.url == ORIGIN_URL
    assert origin.published == "2014-03-31"
    assert origin.domain == "pictures.reuters.com"


def test_map_carries_claim_components():
    result = map_run_to_investigation(build_synthetic_run())
    assert result.claimComponents
    assert {c.dimension for c in result.claimComponents} >= {
        "location",
        "date",
        "event",
        "attribution",
    }
    assert all(c.id and c.label and c.status for c in result.claimComponents)


def test_map_search_transparency_reports_queries_providers_and_counts():
    run = build_synthetic_run()
    run.phase_c.queries = ["q1", "q2"]
    run.phase_c.sources = [
        CandidateSource(
            url="https://example.com/1",
            title="One",
            provider="real_search",
        ),
        CandidateSource(
            url="https://example.com/2",
            title="Two",
            provider="real_search",
        ),
    ]
    run.image_matches = [
        ImageSearchResult(
            title="match",
            url="https://images.example/1",
            image_url="https://images.example/1.png",
            match_type="similar",
            provider="real_image_search",
        )
    ]
    run.notes = ["Reverse-image search ran."]
    result = map_run_to_investigation(run)
    assert result.search is not None
    assert result.search.queries == ["q1", "q2"]
    assert set(result.search.providers) == {"real_search", "real_image_search"}
    assert "Reverse-image search ran." in result.search.notes
    assert result.search.sourceCount == 2
    assert result.search.imageMatchCount == 1
