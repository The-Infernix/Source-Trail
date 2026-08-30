"""Tests for the Phase 2 Evidence Intelligence layer.

Uses the same deterministic `build_synthetic_run()` fixture as the mapper
tests so every assertion runs against real derived data — never fixtures of
the Phase 2 output itself.
"""

from app.domain.context import SourceContext
from app.domain.image_search import ImageSearchResult
from app.domain.phase_e import ContextComparison, ContextPair, PhaseEOutput
from app.services.evidence_intelligence import (
    build_counter_evidence,
    build_evidence_dna,
    build_evidence_intelligence,
    build_evidence_objects,
    build_narrative,
    build_source_lineage,
)
from tests.test_investigation_mapper import build_synthetic_run


# --- Evidence objects -------------------------------------------------------


def test_evidence_objects_are_typed_and_carry_provenance():
    objects = build_evidence_objects(build_synthetic_run())
    assert objects, "expected at least the claim object"
    by_id = {o.id: o for o in objects}
    assert "obj_claim" in by_id
    claim_obj = by_id["obj_claim"]
    assert claim_obj.type == "CLAIM"
    assert claim_obj.content
    assert claim_obj.provenance
    source_objs = [o for o in objects if o.id.startswith("src_")]
    assert source_objs, "expected the trail sources as evidence objects"
    assert all(o.type in ("ARTICLE", "SOCIAL_POST", "SOURCE") for o in source_objs)


def test_evidence_objects_are_never_truth_probabilities():
    objects = build_evidence_objects(build_synthetic_run())
    for obj in objects:
        assert obj.similarity is None or 0 <= obj.similarity <= 1
        # No verdict-bearing fields exist on the object by construction.
        assert not any(
            marker in (o or "").lower()
            for marker in ("true", "false", "fake", "real")
            for o in [obj.content]
        )


# --- Evidence DNA -----------------------------------------------------------


def test_dna_has_expected_dimensions_for_origin():
    run = build_synthetic_run()
    origin = next(
        n for n in run.phase_d.trail.nodes if n.kind == "origin"
    )
    run.image_matches = [
        ImageSearchResult(
            url=origin.url,
            similarity=0.96,
            provider="test",
            perceptual_hash="deadbeef",
        )
    ]
    origin.perceptual_hash = "deadbeef"
    dna_by_id = {d.node_id: d for d in build_evidence_dna(run)}
    dna = dna_by_id[origin.id]
    keys = {d.key for d in dna.dimensions}
    assert "image" in keys
    assert "date" in keys
    assert "location" in keys
    assert "event" in keys


def test_dna_image_uses_provider_similarity():
    run = build_synthetic_run()
    origin = next(n for n in run.phase_d.trail.nodes if n.kind == "origin")
    origin.perceptual_hash = "abcd1234"
    run.image_matches = [
        ImageSearchResult(
            url=origin.url,
            similarity=0.91,
            provider="test",
            perceptual_hash="abcd1234",
        )
    ]
    dna = build_evidence_dna(run)
    origin_dna = next(d for d in dna if d.node_id == origin.id)
    image_dim = next(d for d in origin_dna.dimensions if d.key == "image")
    assert image_dim.alignment == 0.91
    assert image_dim.level == "OBSERVED"
    assert "similarity" in image_dim.observation.lower()


def test_dna_date_detects_temporal_mismatch():
    run = build_synthetic_run()
    run.structured_claim.temporal_reference = "2026-08-11"
    origin = next(n for n in run.phase_d.trail.nodes if n.kind == "origin")
    dna = build_evidence_dna(run)
    origin_dna = next(d for d in dna if d.node_id == origin.id)
    date_dim = next(d for d in origin_dna.dimensions if d.key == "date")
    assert date_dim.alignment is not None
    assert date_dim.alignment < 0.5, "2014 origin vs claimed 2026 should mismatch"
    assert "major mismatch" in date_dim.outcome or "limited" in date_dim.outcome


def test_dna_unknown_when_data_missing():
    run = build_synthetic_run()
    factcheck = next(
        n for n in run.phase_d.trail.nodes if n.kind == "factcheck"
    )
    factcheck.context = None
    factcheck.published = None
    dna = build_evidence_dna(run)
    fc_dna = next(d for d in dna if d.node_id == factcheck.id)
    unknown = [d for d in fc_dna.dimensions if d.level == "UNKNOWN"]
    assert unknown, "node without context/date must report UNKNOWN dimensions"


def test_dna_attribution_conflict_is_derived_not_deceptive():
    run = build_synthetic_run()
    origin = next(n for n in run.phase_d.trail.nodes if n.kind == "origin")
    dna = build_evidence_dna(run)
    origin_dna = next(d for d in dna if d.node_id == origin.id)
    attr = next(d for d in origin_dna.dimensions if d.key == "attribution")
    assert attr.level == "DERIVED"
    assert "Reuters" in attr.observation
    # The wording is about attribution, never about intent to deceive.
    assert "deceiv" not in attr.observation.lower()


# --- Source lineage ---------------------------------------------------------


def test_lineage_groups_publishers_by_shared_origin():
    run = build_synthetic_run()
    lineages, graph = build_source_lineage(run)
    assert len(lineages) == 2
    roots = {l.root for l in lineages}
    assert "reuters" in roots or "Reuters" in " ".join(roots)
    # The graph exposes every level: root, publishers, sources.
    kinds = {n.kind for n in graph}
    assert {"origin", "publisher", "source"} <= kinds
    nodes_with_parent = [n for n in graph if n.parent_id]
    assert nodes_with_parent, "lineage nodes must carry parent references"


def test_lineage_counts_never_conflate_levels():
    run = build_synthetic_run()
    lineages, graph = build_source_lineage(run)
    urls = len(run.phase_d.normalized_sources)
    source_leaves = [n for n in graph if n.kind == "source"]
    assert urls == 2
    # One leaf per normalized source; lineages never exceed publisher count.
    assert len(source_leaves) == 2
    assert len(lineages) <= 2


# --- Narrative mutation -----------------------------------------------------


def test_narrative_is_chronological_and_derived():
    run = build_synthetic_run()
    stages = build_narrative(run)
    assert stages, "dated trail nodes must produce narrative stages"
    dates = [s.published for s in stages if s.published]
    assert dates == sorted(dates), "stages must be chronological"
    # The submitted post is a narrative stage carrying the claim; earlier
    # stages carry captions/events but never the claim itself.
    assert any(s.claim == run.structured_claim.claim for s in stages)
    assert isinstance(stages[-1].changes, list)


def test_narrative_without_dated_nodes_is_empty():
    run = build_synthetic_run()
    for node in run.phase_d.trail.nodes:
        node.published = None
        node.context = None
    assert build_narrative(run) == []


# --- Counter-evidence -------------------------------------------------------


def test_counter_evidence_is_derived_from_run_gaps():
    run = build_synthetic_run()
    items = build_counter_evidence(run)
    assert items, "a run with an origin must yield counter-evidence targets"
    titles = " ".join(i.title for i in items).lower()
    assert "dated" in titles or "metadata" in titles
    for item in items:
        assert item.why
        assert item.basis
        # These are search targets, not findings — no verdict vocabulary.
        assert not any(
            marker in f"{item.title} {item.why}".lower()
            for marker in ("proves", "disproves", "fake", "false")
        )


def test_counter_evidence_reflects_missing_origin():
    run = build_synthetic_run()
    run.phase_e.origin_found = False
    run.phase_e.comparisons = []
    run.phase_e.original = ContextPair()
    run.phase_e.current = ContextPair()
    items = build_counter_evidence(run)
    assert any("predates" in i.title.lower() for i in items)
    assert any("origin_found=False" in i.basis for i in items)


# --- Integration ------------------------------------------------------------


def test_intelligence_block_assembles_all_layers():
    result = build_evidence_intelligence(build_synthetic_run())
    assert result.objects
    assert result.dna
    assert result.counterEvidence
    assert result.objects[0].id
    assert result.dna[0].node_id


def test_mapper_emits_intelligence_block():
    from app.services.investigation_mapper import map_run_to_investigation

    result = map_run_to_investigation(build_synthetic_run())
    assert result.intelligence is not None
    assert result.intelligence.dna
    assert result.sourceIndependence.lineageCount >= 1
