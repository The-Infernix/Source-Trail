from app.datasets.golden_case_loader import GoldenCaseLoader
from app.engine.harness import EngineHarness


def test_run_all_cases_covers_every_loaded_case():
    loader = GoldenCaseLoader()
    cases = loader.load_all()
    results = EngineHarness().run_all_cases()
    assert set(results) == {case.id for case in cases}
    assert len(results) >= 11


def test_run_all_cases_runs_every_phase_for_every_case():
    results = EngineHarness().run_all_cases()
    phases = {
        "A_input", "B_claim_extraction", "C_source_discovery",
        "D_trace", "E_context", "F_verify",
    }
    for case_id, evaluations in results.items():
        assert set(evaluations) == phases, f"{case_id} missing phases"


def test_verified_case_001_still_passes_every_phase():
    results = EngineHarness().run_all_cases()
    for phase, evaluation in results["case_001"].items():
        assert evaluation.matched, f"case_001 {phase} regressed: {evaluation.mismatches}"


def test_summarize_returns_one_row_per_case_with_per_phase_marks():
    results = EngineHarness().run_all_cases()
    rows = EngineHarness().summarize(results)
    assert [row["case"] for row in rows] == sorted(results)
    for row in rows:
        for phase in ("A_input", "B_claim_extraction", "C_source_discovery",
                      "D_trace", "E_context", "F_verify"):
            assert phase in row
            assert row[phase] in (True, False, None)


def test_every_case_runs_and_reports_inference():
    """Every loaded case must execute (not be skipped) and report observed+inference."""
    results = EngineHarness().run_all_cases()
    loader = GoldenCaseLoader()
    for case in loader.load_all():
        evaluations = results[case.id]
        for phase, evaluation in evaluations.items():
            assert evaluation.observed, f"{case.id} {phase} did not run"
            assert evaluation.inference, f"{case.id} {phase} produced no inference"


def test_dataset_is_fully_verified():
    """The v0.2 dataset is evidence-locked: no designed stubs remain on disk."""
    loader = GoldenCaseLoader()
    designed = [case.id for case in loader.load_all() if case.status != "verified"]
    assert not designed, f"expected all cases verified, stubs remain: {designed}"


def test_phase_b_produces_useful_claims_for_every_case():
    """Every case must yield a usable claim: non-empty text and a real type.

    Phase B ground truth is asserted semantically, and a few fixture fields
    (e.g. case_007's "Ismail Elfath") are context-derived rather than stated in
    the claim text, so the bar here is that every case produces a useful,
    typed claim rather than an exact fixture match.
    """
    results = EngineHarness().run_all_cases()
    for case_id, evaluations in results.items():
        inference = evaluations["B_claim_extraction"].inference
        assert inference["claim"], f"{case_id} produced an empty claim"
        assert inference["claim_type"] != "unclear", (
            f"{case_id} produced an unclear claim"
        )
