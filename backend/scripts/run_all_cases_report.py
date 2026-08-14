"""Multi-case batch report: run A -> F against every golden case on disk.

Designed cases (status != 'verified') run too and their gaps are shown, so the
report surfaces exactly which manipulation types the engine handles today and
which it does not. No network is used: the fixture-grounded
GoldenCaseSearchProvider backs Phase C.
"""

from __future__ import annotations

import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.datasets.golden_case_loader import GoldenCaseLoader  # noqa: E402
from app.engine.harness import EngineHarness  # noqa: E402

PHASES = ("A_input", "B_claim_extraction", "C_source_discovery",
          "D_trace", "E_context", "F_verify")


def context_row(evaluations) -> str:
    """Condense the Phase E outcome into contextStatus + change count.

    This is the MIL-critical distinction: COMPARED/0 changes means the
    contexts were verified identical, while INSUFFICIENT means no reliable
    origin was established and nothing about context was claimed.
    """
    evaluation = evaluations["E_context"]
    if evaluation is None:
        return "      n/a"
    inference = evaluation.inference
    status = "COMPARED" if inference.get("origin_found") else "INSUFFICIENT"
    changes = sum(
        1
        for c in inference.get("comparisons", [])
        if c.get("change_type") != "same"
    )
    return f"{status} ({changes} changes)"


def main() -> None:
    loader = GoldenCaseLoader()
    harness = EngineHarness()
    cases = {case.id: case for case in loader.load_all()}
    results = harness.run_all_cases()
    rows = harness.summarize(results)

    print("=" * 78)
    print(f"MULTI-CASE BATCH — A -> F  |  {len(cases)} case(s) loaded")
    print("=" * 78)
    print(f"{'case':<10} {'status':<10} {'A':<5} {'B':<5} {'C':<5} {'D':<5} {'E':<5} {'F':<5}  context")
    for row in rows:
        case = cases[row["case"]]
        marks = "".join(
            ("PASS" if row[p] is True else "FAIL" if row[p] is False else " n/a") + " "
            for p in PHASES
        )
        print(
            f"{row['case']:<10} [{case.status:<8}] {marks} "
            f"{context_row(results[row['case']])}"
        )
    print("-" * 78)
    print("PASS = phase matches its golden expectation; FAIL = gap (see below).")
    print("Cases with status 'designed' are stubs: media/evidence not yet locked.")
    print("context = Phase E origin_found -> COMPARED, else INSUFFICIENT (+ #changes).")
    print()

    for row in rows:
        case = cases[row["case"]]
        failures = [(p, row[f"{p}_mismatches"]) for p in PHASES
                    if row[p] is False and row[f"{p}_mismatches"]]
        if not failures:
            print(f"{row['case']}: ALL PHASES PASS")
            continue
        print(f"{row['case']} ({case.type}):")
        for phase, mismatches in failures:
            for mismatch in mismatches[:4]:
                print(f"  [{phase}] {mismatch}")
    print()
    passed = sum(1 for row in rows if all(row[p] is True for p in PHASES))
    print(f"SUMMARY: {passed}/{len(rows)} case(s) fully pass A->F.")


if __name__ == "__main__":
    main()
