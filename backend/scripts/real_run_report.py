"""Controlled experiment: golden baseline vs real-web A -> F run.

Runs the engine twice on the same user input:
  1. Baseline  - GoldenCaseSearchProvider (fixture-grounded mock)
  2. Real      - RealSearchProvider (DuckDuckGo Lite/Yahoo failover) +
                 RealImageSearchProvider (Yandex reverse-image search)

case.json is loaded ONLY as the evaluator (expected ground truth). The real
investigation path (app.engine.real_run) never touches the fixture.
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

from app.adapters.real_image_search_provider import RealImageSearchProvider  # noqa: E402
from app.adapters.real_search_provider import RealSearchProvider  # noqa: E402
from app.engine.harness import (  # noqa: E402
    EngineHarness,
    _check_claim,
    _check_context,
    _check_trail,
    _check_verification,
)
from app.engine.real_run import run_investigation  # noqa: E402
from app.services.input_service import RawInput  # noqa: E402


# --- User-provided input (typed here, exactly as a user would submit it) ---
# The viral image was circulating on Facebook/X during the Feb 2023
# Turkey-Syria earthquake. The image URL below is the real, widely shared copy
# (as hosted by AP's newsroom CDN).
VIRAL_IMAGE_URL = (
    "https://dims.apnews.com/dims4/default/dc30d10/2147483647/strip/true/"
    "crop/3000x1999+0+35/resize/980x653!/quality/90/"
    "?url=https%3A%2F%2Fstorage.googleapis.com%2Fafs-prod%2Fmedia%2Fafs%3A"
    "Medium%3A878414037988%2F3000.jpeg"
)
CLAIM_TEXT = "This rescue dog worked all night and saved 10 lives in the Turkey earthquake."


def build_input() -> RawInput:
    return RawInput(
        type="image",
        content=VIRAL_IMAGE_URL,
        extracted_text=CLAIM_TEXT,
        metadata={
            "platform": ["Facebook", "X (Twitter)"],
            "claimed_date": "2023-02-06",
        },
        visual_reference=VIRAL_IMAGE_URL,
    )


def check_phase_c(expected: dict, real) -> dict:
    """Discovery recall: did we find the original source and the fact-checks?"""
    candidates = real.phase_c.sources
    urls = {c.url for c in candidates}
    haystack = " | ".join(
        f"{c.title} {c.snippet} {c.url}".lower() for c in candidates
    )
    expected_urls = {e.url for e in _EVIDENCE}
    found_fc = sorted(expected_urls & urls)
    origin_found = any(
        token in haystack
        for token in ("oso", "mudslide", "2014", "reuters", "rick wilking")
    )
    mismatches: list[str] = []
    if not candidates:
        mismatches.append("no candidate sources discovered")
    if not found_fc and origin_found:
        mismatches.append("found origin context but no known fact-check article")
    if not origin_found and not found_fc:
        mismatches.append("no expected evidence article nor origin signal found")
    return {
        "total": len(candidates),
        "evidence_urls_found": found_fc,
        "origin_signal": origin_found,
        "matched": not mismatches,
        "mismatches": mismatches,
    }


def mark(ok: bool) -> str:
    return "PASS" if ok else "FAIL"


def main() -> None:
    global _EVIDENCE
    harness = EngineHarness()
    case = harness.loader.load("case_001")
    _EVIDENCE = case.evidence

    print("=" * 78)
    print("CONTROLLED EXPERIMENT — A -> F  |  case_001 (Tryon/Oso)")
    print("=" * 78)
    print(f"Input claim : {CLAIM_TEXT}")
    print(f"Input image : {VIRAL_IMAGE_URL[:70]}...")
    print("Engine executed with NO fixture access; case.json loaded as evaluator only.\n")

    # ---- Baseline (golden mock provider) ----
    baseline = harness.run_all(case)

    # ---- Real run (live providers) ----
    print("Contacting live providers (DuckDuckGo Lite/Yahoo + Yandex image)...")
    real_search = RealSearchProvider()
    real_image = RealImageSearchProvider()
    real = run_investigation(
        build_input(), search=real_search, image_search=real_image
    )
    real_search.close()

    print()
    print("PER-PHASE COMPARISON")
    print("-" * 78)
    print(f"{'Phase':<22}{'Baseline':<12}{'Real':<12}  Detail")
    print("-" * 78)

    # A
    b_a = baseline["A_input"]
    a_ok = real.normalized.type == "image"
    print(f"{'A_input':<22}{mark(b_a.matched):<12}{mark(a_ok):<12}  input normalized as {real.normalized.type}")

    # B
    b_b = baseline["B_claim_extraction"]
    b_expected = case.engine_phases.b_claim_extraction
    b_mis = _check_claim(b_expected, real.structured_claim) if b_expected else []
    print(f"{'B_claim_extraction':<22}{mark(b_b.matched):<12}{mark(not b_mis):<12}  claim={real.structured_claim.claim!r}")
    for m in b_mis:
        print(f"{'':<46}  mismatch: {m}")

    # C
    c_check = check_phase_c(dict(case.engine_phases.c_source_discovery), real)
    b_c = baseline["C_source_discovery"]
    print(f"{'C_source_discovery':<22}{mark(b_c.matched):<12}{mark(c_check['matched']):<12}  {c_check['total']} candidate(s); evidence found: {len(c_check['evidence_urls_found'])}/{len(_EVIDENCE)}; origin signal: {c_check['origin_signal']}")
    for u in c_check["evidence_urls_found"]:
        print(f"{'':<46}  found expected evidence: {u}")
    for n in real.phase_c.notes:
        print(f"{'':<46}  note: {n}")
    print(f"{'':<46}  image leg notes: {'; '.join(real.notes) or 'none'}")
    print(f"{'':<46}  image matches retrieved: {len(real.image_matches)}")

    # D
    d_mis = _check_trail(dict(case.engine_phases.d_trace).get("expected_chain", []), real.phase_d.trail)
    b_d = baseline["D_trace"]
    edges = real.phase_d.trail.edges
    rels = sorted({e.relationship for e in edges})
    kinds = sorted({n.kind for n in real.phase_d.trail.nodes})
    print(f"{'D_trace':<22}{mark(b_d.matched):<12}{mark(not d_mis):<12}  nodes={len(real.phase_d.trail.nodes)} kinds={kinds} rels={rels}")
    for m in d_mis:
        print(f"{'':<46}  mismatch: {m}")

    # E
    e_mis = _check_context(dict(case.engine_phases.e_context).get("expected_changes", []), real.phase_e)
    b_e = baseline["E_context"]
    print(f"{'E_context':<22}{mark(b_e.matched):<12}{mark(not e_mis):<12}  comparisons={len(real.phase_e.comparisons)}")
    for m in e_mis:
        print(f"{'':<46}  mismatch: {m}")

    # F
    f_mis = _check_verification(dict(case.engine_phases.f_verify), real.phase_f)
    b_f = baseline["F_verify"]
    print(f"{'F_verify':<22}{mark(b_f.matched):<12}{mark(not f_mis):<12}  findings={len(real.phase_f.findings)}")
    for m in f_mis:
        print(f"{'':<46}  mismatch: {m}")

    print("-" * 78)
    print("\nREAL DISCOVERY SAMPLE")
    for c in real.phase_c.sources[:8]:
        print(f"  - {c.title[:70]} | {c.url[:80]} | provider={c.provider}")

    print("\nREAL TRAIL (nodes)")
    for n in real.phase_d.trail.nodes:
        print(f"  - {n.id} [{n.kind}] {n.label[:60]} {n.url or ''}")

    print("\nREAL IMAGE LEG")
    for m in real.image_matches[:5]:
        print(f"  - {m.title[:60]} | {m.url[:70]} | hash={m.perceptual_hash[:12]}...")
    for n in real.notes:
        print(f"  note: {n}")

    print("\nSUMMARY")
    real_ok = {
        "A": a_ok,
        "B": not b_mis,
        "C": c_check["matched"],
        "D": not d_mis,
        "E": not e_mis,
        "F": not f_mis,
    }
    baseline_ok = {
        "A": baseline["A_input"].matched,
        "B": baseline["B_claim_extraction"].matched,
        "C": baseline["C_source_discovery"].matched,
        "D": baseline["D_trace"].matched,
        "E": baseline["E_context"].matched,
        "F": baseline["F_verify"].matched,
    }
    print(f"{'Phase':<8}{'Baseline':<12}{'Real':<12}")
    for phase in "ABCDEF":
        print(f"{phase:<8}{mark(baseline_ok[phase]):<12}{mark(real_ok[phase]):<12}")
    print("\nLegend: PASS = matches golden expectation; FAIL = gap (see detail).")


if __name__ == "__main__":
    main()
