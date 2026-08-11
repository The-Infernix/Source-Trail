from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from app.adapters.deterministic_source_matcher import DeterministicSourceMatcher
from app.adapters.golden_case_search_provider import GoldenCaseSearchProvider
from app.datasets.golden_case_loader import GoldenCase, GoldenCaseLoader
from app.domain.media import MediaIdentity, extract_archive_reference
from app.domain.phase_b import PhaseBOutput
from app.domain.phase_c_args import PhaseCArgs
from app.domain.phase_d import SourceTrail
from app.domain.phase_d_args import PhaseDArgs
from app.domain.phase_e import PhaseEOutput
from app.domain.phase_e_args import PhaseEArgs
from app.domain.phase_f import PhaseFOutput
from app.domain.phase_f_args import PhaseFArgs
from app.schemas.golden_case import ClaimExtractionExpectation
from app.services.claim_extractor import StructuredClaim, extract_claim
from app.services.input_service import NormalizedInput, RawInput, normalize_input
from app.services.phase_c_pipeline import run as run_phase_c_pipeline
from app.services.phase_d_pipeline import run as run_phase_d_pipeline
from app.services.phase_e_pipeline import run as run_phase_e_pipeline
from app.services.phase_f_pipeline import run as run_phase_f_pipeline


class EngineEvaluation(BaseModel):
    """One phase result, keeping ground truth strictly separate.

    - observed:   what the system actually received
    - inference:  what the system concluded from it
    - expected:   what the golden dataset says should be found
    """

    phase: str
    observed: dict[str, Any]
    inference: dict[str, Any]
    expected: dict[str, Any]
    matched: bool = True
    mismatches: list[str] = Field(default_factory=list)


def _input_metadata(case: GoldenCase) -> dict[str, Any]:
    return {
        "platform": case.input.platform,
        "claimed_date": case.input.claimed_date,
    }


def _norm(value: str) -> str:
    """Fold a field to comparable text: lowercase, alphanumerics + spaces only."""
    value = value.lower()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def _semantic_match(expected: str, actual: str | None) -> bool:
    """Assert expected against actual by either-direction substring containment.

    The fixtures declare Phase B ground truth semantically ("never
    sentence-exact"), so a produced "earthquake" matches the fixture's
    "Turkey earthquake", and a produced "Palm Beach" matches the fixture's
    "Palm Beach, Florida".
    """
    if not expected or not actual:
        return False
    expected_norm, actual_norm = _norm(expected), _norm(actual)
    return bool(actual_norm) and (
        expected_norm in actual_norm or actual_norm in expected_norm
    )


def _check_claim(
    expected: ClaimExtractionExpectation, actual: StructuredClaim
) -> list[str]:
    mismatches: list[str] = []
    if expected.location and not _semantic_match(expected.location, actual.location):
        mismatches.append(f"location: expected {expected.location!r}, got {actual.location!r}")
    if expected.event and not _semantic_match(expected.event, actual.event):
        mismatches.append(f"event: expected {expected.event!r}, got {actual.event!r}")
    if expected.claim_type and actual.claim_type != expected.claim_type:
        mismatches.append(
            f"claim_type: expected {expected.claim_type!r}, got {actual.claim_type!r}"
        )
    if expected.date and not _semantic_match(expected.date, actual.temporal_reference):
        mismatches.append(
            f"temporal: expected {expected.date!r}, got {actual.temporal_reference!r}"
        )
    for entity in expected.entities:
        if not any(_semantic_match(entity, candidate) for candidate in actual.entities):
            mismatches.append(f"entity missing: {entity!r}")
    return mismatches


def _check_trail(expected_chain: list[dict[str, Any]], trail: SourceTrail) -> list[str]:
    """Assert the provenance chain ground truth against the produced trail."""
    mismatches: list[str] = []
    if not any(e.relationship == "SAME_MEDIA" for e in trail.edges):
        mismatches.append("expected a SAME_MEDIA edge")

    for item in expected_chain:
        kind = item.get("kind")
        # The fixture's "article" entries include fact-check coverage; in the
        # engine's node model that is the "factcheck" kind, so accept both.
        kinds = (kind, "factcheck") if kind == "article" else (kind,)
        found = [n for n in trail.nodes if n.kind in kinds]
        if not found:
            mismatches.append(f"no trail node of kind {kind!r} (expected {item.get('node')!r})")
            continue
        if kind in ("origin", "social"):
            expected_date = item.get("date", "").rstrip("+")
            if (
                expected_date
                and "unknown" not in expected_date.lower()
                and not any(expected_date in (n.published or "") for n in found)
            ):
                mismatches.append(f"{kind} node date: expected {expected_date!r}")
    return mismatches


def _check_context(
    expected_changes: list[dict[str, Any]], output: PhaseEOutput
) -> list[str]:
    """Assert every expected dimension was reported as changed (not judged)."""
    mismatches: list[str] = []
    if not output.comparisons:
        return ["phase E produced no comparisons"]

    for item in expected_changes:
        dimension = item.get("dimension")
        found = [c for c in output.comparisons if c.dimension == dimension]
        if not found:
            mismatches.append(f"no comparison for dimension {dimension!r}")
            continue
        if all(c.change_type == "same" for c in found):
            mismatches.append(f"dimension {dimension!r} not detected as changed")
    return mismatches


def _check_verification(
    expected: dict[str, Any], result: PhaseFOutput, *, benign: bool = False
) -> list[str]:
    """Assert every changed dimension received evidence, with type separation.

    `benign` is the negative-control (context_valid) allowance: a case whose
    context is legitimately consistent may produce zero findings, and that is
    the expected outcome rather than a gap. When findings do exist the full
    evidence contract still applies.
    """
    mismatches: list[str] = []
    findings = result.findings
    if not findings:
        if benign:
            return mismatches
        return ["phase F produced no findings"]

    unsupported = [f.dimension for f in findings if not f.evidence]
    if unsupported:
        mismatches.append(f"findings without evidence: {unsupported}")

    types = {item.evidence_type for f in findings for item in f.evidence}
    if "PRIMARY" not in types or "SUPPORTING" not in types:
        mismatches.append("expected both PRIMARY and SUPPORTING evidence types")

    strengths = {item.strength for f in findings for item in f.evidence}
    if not strengths <= {"STRONG", "MODERATE", "WEAK"}:
        mismatches.append(f"unexpected evidence strengths: {strengths}")
    return mismatches


class EngineHarness:
    """Runs engine phases against golden-case fixtures."""

    def __init__(self, cases_dir: str | Path | None = None) -> None:
        self.loader = GoldenCaseLoader(cases_dir)

    def build_raw_input(self, case: GoldenCase) -> RawInput:
        """Derive the Phase A engine input from the fixture, without duplicating it.

        For image/screenshot cases the fixture's claim stands in for what OCR
        would eventually extract; text/url cases use the claim/content directly.
        """
        metadata = _input_metadata(case)

        if case.input.media_type == "text":
            return RawInput(type="text", content=case.input.claim, metadata=metadata)

        if case.input.media_type in ("image", "screenshot"):
            return RawInput(
                type=case.input.media_type,
                content=case.input.media_url or "",
                extracted_text=case.input.claim,
                metadata=metadata,
            )

        return RawInput(
            type=case.input.media_type,
            content=case.input.media_url or case.input.claim,
            metadata=metadata,
        )

    def run_phase_a(self, case: GoldenCase) -> EngineEvaluation:
        raw = self.build_raw_input(case)
        normalized = normalize_input(raw)

        expected = dict(case.engine_phases.a_input)
        mismatches: list[str] = []
        expected_type = expected.get("type")
        if expected_type is not None and expected_type != normalized.type:
            mismatches.append(f"type: expected {expected_type!r}, got {normalized.type!r}")

        return EngineEvaluation(
            phase="A_input",
            observed=raw.model_dump(),
            inference=normalized.model_dump(),
            expected=expected,
            matched=not mismatches,
            mismatches=mismatches,
        )

    def run_phase_b(self, case: GoldenCase) -> EngineEvaluation:
        raw = self.build_raw_input(case)
        normalized = normalize_input(raw)
        claim = extract_claim(normalized)

        expected = case.engine_phases.b_claim_extraction
        mismatches = _check_claim(expected, claim) if expected else []

        return EngineEvaluation(
            phase="B_claim_extraction",
            observed=normalized.model_dump(),
            inference=claim.model_dump(),
            expected=expected.model_dump(exclude_none=True) if expected else {},
            matched=not mismatches,
            mismatches=mismatches,
        )

    def run_a_b(self, case: GoldenCase) -> dict[str, EngineEvaluation]:
        return {
            "A_input": self.run_phase_a(case),
            "B_claim_extraction": self.run_phase_b(case),
        }

    def _phase_b_output(self, case: GoldenCase) -> PhaseBOutput:
        raw = self.build_raw_input(case)
        normalized = normalize_input(raw)
        claim = extract_claim(normalized)
        return PhaseBOutput(structured_claim=claim, claims=[claim.claim])

    def _input_media(self, case: GoldenCase) -> MediaIdentity | None:
        raw = self.build_raw_input(case)
        normalized = normalize_input(raw)
        media_url = (
            raw.content if raw.content.startswith("http") else normalized.visual_reference
        )
        if not media_url:
            return None
        return MediaIdentity(
            media_kind="image" if raw.type in ("image", "screenshot") else "text",
            media_url=media_url,
            archive_reference=extract_archive_reference(media_url),
        )

    def run_phase_c(self, case: GoldenCase) -> EngineEvaluation:
        pb = self._phase_b_output(case)
        result = run_phase_c_pipeline(
            PhaseCArgs(phase_b_output=pb),
            search_provider=GoldenCaseSearchProvider(case),
        )

        expected = dict(case.engine_phases.c_source_discovery)
        mismatches: list[str] = []
        if not result.sources:
            mismatches.append("source discovery returned no candidate sources")
        elif case.input.media_url is not None:
            if not any(s.url == case.input.media_url for s in result.sources):
                mismatches.append("expected the original media archive among candidates")
        elif not any(s.role == "origin" for s in result.sources):
            mismatches.append("expected an origin-role result for the quote")

        return EngineEvaluation(
            phase="C_source_discovery",
            observed=pb.structured_claim.model_dump(),
            inference=result.model_dump(),
            expected=expected,
            matched=not mismatches,
            mismatches=mismatches,
        )

    def run_phase_d(self, case: GoldenCase) -> EngineEvaluation:
        pb = self._phase_b_output(case)
        c_output = run_phase_c_pipeline(
            PhaseCArgs(phase_b_output=pb),
            search_provider=GoldenCaseSearchProvider(case),
        )
        result = run_phase_d_pipeline(
            PhaseDArgs(
                phase_b_output=pb,
                phase_c_output=c_output,
                input_media=self._input_media(case),
            )
        )

        expected = dict(case.engine_phases.d_trace)
        chain: list[dict[str, Any]] = expected.get("expected_chain", [])
        mismatches = _check_trail(chain, result.trail)

        return EngineEvaluation(
            phase="D_trace",
            observed=c_output.model_dump(),
            inference=result.model_dump(),
            expected=expected,
            matched=not mismatches,
            mismatches=mismatches,
        )

    def run_phase_e(self, case: GoldenCase) -> EngineEvaluation:
        pb = self._phase_b_output(case)
        c_output = run_phase_c_pipeline(
            PhaseCArgs(phase_b_output=pb),
            search_provider=GoldenCaseSearchProvider(case),
        )
        d_output = run_phase_d_pipeline(
            PhaseDArgs(
                phase_b_output=pb,
                phase_c_output=c_output,
                input_media=self._input_media(case),
            )
        )
        result = run_phase_e_pipeline(
            PhaseEArgs(phase_b_output=pb, phase_d_output=d_output)
        )

        expected = dict(case.engine_phases.e_context)
        mismatches = _check_context(expected.get("expected_changes", []), result)

        return EngineEvaluation(
            phase="E_context",
            observed=d_output.model_dump(),
            inference=result.model_dump(),
            expected=expected,
            matched=not mismatches,
            mismatches=mismatches,
        )

    def run_a_b_c_d(self, case: GoldenCase) -> dict[str, EngineEvaluation]:
        return {
            "A_input": self.run_phase_a(case),
            "B_claim_extraction": self.run_phase_b(case),
            "C_source_discovery": self.run_phase_c(case),
            "D_trace": self.run_phase_d(case),
        }

    def run_phase_f(self, case: GoldenCase) -> EngineEvaluation:
        pb = self._phase_b_output(case)
        c_output = run_phase_c_pipeline(
            PhaseCArgs(phase_b_output=pb),
            search_provider=GoldenCaseSearchProvider(case),
        )
        d_output = run_phase_d_pipeline(
            PhaseDArgs(
                phase_b_output=pb,
                phase_c_output=c_output,
                input_media=self._input_media(case),
            )
        )
        e_output = run_phase_e_pipeline(
            PhaseEArgs(phase_b_output=pb, phase_d_output=d_output)
        )
        result = run_phase_f_pipeline(
            PhaseFArgs(phase_d_output=d_output, phase_e_output=e_output)
        )

        expected = dict(case.engine_phases.f_verify)
        mismatches = _check_verification(
            expected, result, benign=case.type == "context_valid"
        )

        return EngineEvaluation(
            phase="F_verify",
            observed=e_output.model_dump(),
            inference=result.model_dump(),
            expected=expected,
            matched=not mismatches,
            mismatches=mismatches,
        )

    def run_a_b_c_d_e(self, case: GoldenCase) -> dict[str, EngineEvaluation]:
        evaluations = self.run_a_b_c_d(case)
        evaluations["E_context"] = self.run_phase_e(case)
        return evaluations

    def run_all(self, case: GoldenCase) -> dict[str, EngineEvaluation]:
        evaluations = self.run_a_b_c_d_e(case)
        evaluations["F_verify"] = self.run_phase_f(case)
        return evaluations

    def evaluate(self, case_id: str) -> dict[str, EngineEvaluation]:
        return self.run_all(self.loader.load(case_id))

    def run_all_cases(self) -> dict[str, dict[str, EngineEvaluation]]:
        """Run A -> F against every case on disk (multi-case batch evaluator).

        Keys are case ids; each value is the per-phase run_all() result. The
        batch never skips a case: every case is executed and its per-phase
        matched/mismatches are reported, so placeholder (designed) cases show
        their gaps explicitly rather than being hidden.
        """
        return {case.id: self.run_all(case) for case in self.loader.load_all()}

    def summarize(self, results: dict[str, dict[str, EngineEvaluation]]) -> list[dict[str, Any]]:
        """Collapse a run_all_cases() result into one row per case."""
        rows: list[dict[str, Any]] = []
        for case_id, evaluations in sorted(results.items()):
            row: dict[str, Any] = {"case": case_id}
            for phase in ("A_input", "B_claim_extraction", "C_source_discovery",
                          "D_trace", "E_context", "F_verify"):
                evaluation = evaluations.get(phase)
                row[phase] = evaluation.matched if evaluation else None
                row[f"{phase}_mismatches"] = evaluation.mismatches if evaluation else []
            rows.append(row)
        return rows
