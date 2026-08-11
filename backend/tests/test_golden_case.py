import pytest

from app.datasets.golden_case_loader import GoldenCaseLoader, GoldenCaseNotFoundError
from app.engine.harness import EngineHarness


@pytest.fixture(scope="module")
def loader() -> GoldenCaseLoader:
    return GoldenCaseLoader()


@pytest.fixture(scope="module")
def case(loader: GoldenCaseLoader):
    return loader.load("case_001")


def test_loader_exposes_contract(case):
    assert case.input.media_type == "image"
    assert case.input.claim
    assert case.expected.assessment == "misleading_context"
    assert case.expected.original.source == "Reuters Pictures"
    assert case.engine_phases.b_claim_extraction.location == "Turkey"


def test_golden_case_meets_all_five_criteria(case):
    assert case.status == "verified"
    assert len(case.verified_by) >= 2
    assert case.expected.original.date  # earlier publication established
    assert case.expected.original.source  # authentic media, documented source
    assert case.expected.current.date != case.expected.original.date  # later reuse
    assert set(case.expected.changes)  # context changed
    assert len(case.evidence) >= 2  # multiple reliable sources


def test_loader_raises_for_unknown_case(loader):
    with pytest.raises(GoldenCaseNotFoundError):
        loader.load("case_does_not_exist")


def test_loader_lists_all_cases(loader):
    ids = [case.id for case in loader.load_all()]
    assert "case_001" in ids


def test_evaluation_separates_observed_inferred_expected(case):
    evaluations = EngineHarness().run_a_b(case)
    assert set(evaluations) == {"A_input", "B_claim_extraction"}
    for evaluation in evaluations.values():
        assert {"observed", "inference", "expected"}.issubset(
            evaluation.model_dump().keys()
        )


def test_phase_b_does_not_assess_truth(case):
    evaluation = EngineHarness().run_phase_b(case)
    assert "assessment" not in evaluation.observed
    assert "assessment" not in evaluation.inference


def test_phases_a_and_b_match_golden_case(case):
    evaluations = EngineHarness().run_a_b(case)
    for phase, evaluation in evaluations.items():
        assert evaluation.matched, f"{phase} failed: {evaluation.mismatches}"


def test_phase_c_and_d_run_against_golden_case(case):
    evaluations = EngineHarness().run_a_b_c_d(case)
    assert set(evaluations) == {
        "A_input",
        "B_claim_extraction",
        "C_source_discovery",
        "D_trace",
    }


def test_phase_c_surfaces_original_archive(case):
    evaluation = EngineHarness().run_phase_c(case)
    assert evaluation.matched, evaluation.mismatches
    urls = [s["url"] for s in evaluation.inference["sources"]]
    assert case.input.media_url in urls


def test_phase_d_reconstructs_provenance(case):
    evaluation = EngineHarness().run_phase_d(case)
    trail = evaluation.inference["trail"]

    kinds = {n["kind"] for n in trail["nodes"]}
    assert {"origin", "article", "social", "factcheck"}.issubset(kinds)

    origin = next(n for n in trail["nodes"] if n["kind"] == "origin")
    assert "2014" in origin["published"]
    current = next(n for n in trail["nodes"] if n["kind"] == "social")
    assert "2023-02-06" in current["published"]

    same_media = [e for e in trail["edges"] if e["relationship"] == "SAME_MEDIA"]
    assert len(same_media) == 1
    assert same_media[0]["confidence"] > 0.9
    assert same_media[0]["evidence"]

    assert any(
        e["relationship"] == "CLAIMS" for e in trail["edges"]
    ), "current post must claim the phase-B event"

    groups = trail["groups"]
    assert any(g["relationship"] == "same_publisher" for g in groups)
    assert len({g["note"] for g in groups}) > 1, "publishers must not be conflated"


def test_phase_c_and_d_match_golden_case(case):
    evaluations = EngineHarness().run_a_b_c_d(case)
    for phase in ("C_source_discovery", "D_trace"):
        assert evaluations[phase].matched, (
            f"{phase} failed: {evaluations[phase].mismatches}"
        )


def test_phase_e_runs_in_pipeline(case):
    evaluations = EngineHarness().run_a_b_c_d_e(case)
    assert set(evaluations) == {
        "A_input",
        "B_claim_extraction",
        "C_source_discovery",
        "D_trace",
        "E_context",
    }


def test_phase_e_reconstructs_original_and_current_context(case):
    evaluation = EngineHarness().run_phase_e(case)
    original = evaluation.inference["original"]
    current = evaluation.inference["current"]

    assert original["date"] == case.expected.original.date
    assert original["location"] == case.expected.original.location
    assert original["publisher"] == case.expected.original.source

    assert current["date"] == case.expected.current.date
    assert current["location"] in case.expected.current.location


def test_phase_e_reports_every_expected_dimension_changed(case):
    evaluation = EngineHarness().run_phase_e(case)
    comparisons = {
        c["dimension"]: c for c in evaluation.inference["comparisons"]
    }
    expected_dims = [item["dimension"] for item in case.engine_phases.e_context["expected_changes"]]
    for dimension in expected_dims:
        assert dimension in comparisons, f"missing {dimension} comparison"
        assert comparisons[dimension]["change_type"] != "same", (
            f"{dimension} should be detected as changed"
        )


def test_phase_e_produces_no_verdict(case):
    evaluation = EngineHarness().run_phase_e(case)
    dump = evaluation.inference
    assert "assessment" not in dump
    assert "verdict" not in dump


def test_phase_e_matches_golden_case(case):
    evaluation = EngineHarness().run_phase_e(case)
    assert evaluation.matched, evaluation.mismatches


def test_phase_f_runs_in_pipeline(case):
    evaluations = EngineHarness().run_all(case)
    assert set(evaluations) == {
        "A_input",
        "B_claim_extraction",
        "C_source_discovery",
        "D_trace",
        "E_context",
        "F_verify",
    }


def test_phase_f_every_change_has_evidence(case):
    evaluation = EngineHarness().run_phase_f(case)
    findings = evaluation.inference["findings"]
    assert len(findings) >= 5
    for finding in findings:
        assert finding["evidence"], f"{finding['dimension']} has no evidence"
        assert finding["evidence_summary"]


def test_phase_f_distinguishes_primary_and_supporting(case):
    evaluation = EngineHarness().run_phase_f(case)
    types = {
        item["evidence_type"]
        for finding in evaluation.inference["findings"]
        for item in finding["evidence"]
    }
    assert "PRIMARY" in types
    assert "SUPPORTING" in types


def test_phase_f_evidence_points_to_real_nodes(case):
    evaluation = EngineHarness().run_phase_f(case)
    d_trail = EngineHarness().run_phase_d(case).inference["trail"]
    node_ids = {n["id"] for n in d_trail["nodes"]}
    for finding in evaluation.inference["findings"]:
        for item in finding["evidence"]:
            assert item["source_id"] in node_ids


def test_phase_f_does_not_overcount_independence(case):
    evaluation = EngineHarness().run_phase_f(case)
    finding = evaluation.inference["findings"][0]
    corroborators = [
        e for e in finding["evidence"] if e["evidence_type"] == "SUPPORTING"
    ]
    assert len(corroborators) >= 4, "expected multiple fact-check sources"
    assert finding["evidence_summary"]
    assert "independent publisher group" in finding["evidence_summary"]


def test_phase_f_produces_no_verdict(case):
    evaluation = EngineHarness().run_phase_f(case)
    dump = evaluation.inference
    assert "assessment" not in dump
    assert "verdict" not in dump


def test_phase_f_matches_golden_case(case):
    evaluation = EngineHarness().run_phase_f(case)
    assert evaluation.matched, evaluation.mismatches
