"""Phase G implementation: responsible guidance from the evidence trail.

G converts the frozen A->F outputs into statements SourceTrail can
responsibly make, the uncertainties it must flag, and a question that hands
the judgment back to the user. It never produces a verdict: no claim is
classified true or false, and no intent is attributed.
"""

from app.domain.phase_g import (
    Confidence,
    GuidanceStatement,
    PhaseGOutput,
    YourPart,
)
from app.domain.phase_g_args import PhaseGArgs
from app.domain.verification_result import VerificationFinding

_NO_RELIABLE_ORIGIN_TEXT = (
    "No discovered source could be verified as the same media, so we could not "
    "compare an earlier version of it."
)

_NO_MEDIA_FOUND_TEXT = (
    "This media could not be identified: no sources about it were found, so "
    "its origin and context could not be established."
)

_CONSISTENT_TEXT = (
    "The media you submitted matches the earliest verified version we found; "
    "their context is consistent."
)


class DeterministicGuidanceAnalyzer:
    """Phase G implementation using deterministic rules and explicit basis.

    Every statement carries a ``basis`` naming the phase observation it rests
    on, so guidance is traceable back to a finding or a trail conclusion.
    Confidence is derived from the evidence attached to each Phase F finding,
    never from a model guess.
    """

    def analyze(self, args: PhaseGArgs) -> PhaseGOutput:
        origin_found = args.phase_e_output.origin_found
        findings = args.phase_f_output.findings

        if not origin_found:
            return self._insufficient_origin(args)
        if not findings:
            return self._consistent(args)
        return self._changes(args, findings)

    # --- shapes ------------------------------------------------------------

    def _insufficient_origin(self, args: PhaseGArgs) -> PhaseGOutput:
        nothing_found = not args.phase_d_output.normalized_sources
        statement = GuidanceStatement(
            text=_NO_MEDIA_FOUND_TEXT if nothing_found else _NO_RELIABLE_ORIGIN_TEXT,
            confidence="LOW",
            basis="E origin_found=False",
            kind="provenance",
        )
        return PhaseGOutput(
            statements=[statement],
            uncertainties=[
                "A reliable earlier version of this media was not established."
            ],
            guidedQuestion=(
                "Can you find where this media first appeared, or who originally "
                "posted it?"
            ),
            actions=(
                [
                    "Try a reverse-image search on another service (e.g. Google "
                    "or Bing Images)",
                    "Look for the media on the original platform or archive",
                ]
                if nothing_found
                else [
                    "Open the articles about the claim (shown as discovery only)",
                    "Look for the media on the original platform or archive",
                ]
            ),
            your_part=YourPart(
                headline="Look for where this media first appeared",
                why=(
                    _NO_MEDIA_FOUND_TEXT
                    if nothing_found
                    else (
                        "No discovered source could be verified as the same media, "
                        "so the first step is finding who originally posted it."
                    )
                ),
                basis="E origin_found=False",
                linksTo="Trace",
            ),
            notes=["Insufficient origin: no same-media source could be verified."],
        )

    def _consistent(self, args: PhaseGArgs) -> PhaseGOutput:
        origin_exists = any(
            n.kind == "origin" for n in args.phase_d_output.trail.nodes
        )
        corroboration = self._corroboration_count(args.phase_d_output.trail.nodes)
        confidence: Confidence = "HIGH" if origin_exists else "MODERATE"
        return PhaseGOutput(
            statements=[
                GuidanceStatement(
                    text=_CONSISTENT_TEXT,
                    confidence=confidence,
                    basis="E: 0 dimension changes; SAME_MEDIA origin verified",
                    kind="context_consistent",
                )
            ],
            uncertainties=[
                "Consistent context does not verify the claim's accuracy."
            ],
            guidedQuestion="Is the claim itself accurate?",
            actions=[
                "Check the claim's facts against an independent source",
                "Verify who is saying it and why",
            ],
            your_part=YourPart(
                headline="Check the claim's facts against an independent source",
                why=(
                    "The context matched the earliest version we found — the "
                    "open question is the claim itself, not the context."
                ),
                basis="E: 0 dimension changes",
                linksTo="Verify",
            ),
            notes=[
                f"Benign path: 0 context changes; {corroboration} corroborating "
                "source(s) found."
            ],
        )

    def _changes(self, args: PhaseGArgs, findings: list[VerificationFinding]) -> PhaseGOutput:
        statements = [
            self._statement_for(finding)
            for finding in findings
        ]
        uncertainties: list[str] = []
        for finding in findings:
            types = {item.evidence_type for item in finding.evidence}
            if "CONFLICTING" in types:
                uncertainties.append(
                    f"Conflicting evidence exists for the {finding.dimension} change."
                )
            elif not finding.evidence:
                uncertainties.append(
                    f"No evidence supports the {finding.dimension} change."
                )

        dimensions = self._dimensions(findings)
        earliest = next(
            (n for n in args.phase_d_output.trail.nodes if n.kind == "origin"),
            None,
        )
        return PhaseGOutput(
            statements=statements,
            uncertainties=uncertainties,
            guidedQuestion=(
                f"Does the change in {dimensions} matter for what this media is "
                "being used to say?"
            ),
            actions=[
                "Open the earliest verified version linked in the trail",
                "Compare the captions yourself",
                "Look for who first shared the media with this new context",
            ],
            your_part=YourPart(
                headline="Open the earliest verified version in the trail",
                why=(
                    f"Because the {dimensions} changed, the earliest version "
                    "shows what was reused before this caption."
                ),
                basis=self._basis(findings[0]),
                linksTo=earliest.label if earliest is not None else "Trace",
            ),
            notes=[
                f"Derived {len(statements)} statement(s) from {len(findings)} "
                "finding(s)."
            ],
        )

    # --- helpers -----------------------------------------------------------

    @staticmethod
    def _statement_for(finding: VerificationFinding) -> GuidanceStatement:
        if finding.original and finding.current:
            text = (
                f"The {finding.dimension} changed from '{finding.original}' "
                f"to '{finding.current}'."
            )
        else:
            text = f"The {finding.dimension} changed."
        return GuidanceStatement(
            text=text,
            confidence=DeterministicGuidanceAnalyzer._confidence(finding),
            basis=DeterministicGuidanceAnalyzer._basis(finding),
            kind="context_change",
        )

    @staticmethod
    def _basis(finding: VerificationFinding) -> str:
        primary = sum(1 for e in finding.evidence if e.evidence_type == "PRIMARY")
        supporting = sum(1 for e in finding.evidence if e.evidence_type == "SUPPORTING")
        domains = {e.domain for e in finding.evidence if e.domain}
        return (
            f"F finding '{finding.dimension}' "
            f"({primary} primary, {supporting} supporting, {len(domains)} domains)"
        )

    @staticmethod
    def _confidence(finding: VerificationFinding) -> Confidence:
        """Derive a statement confidence from the finding's evidence.

        The ladder is enumerated so the mapping is auditable:

        - CONFLICTING or INSUFFICIENT evidence -> LOW
        - >= 2 PRIMARY items across >= 2 distinct publisher domains -> HIGH
        - >= 1 PRIMARY item, or >= 2 SUPPORTING across distinct domains -> MODERATE
        - otherwise -> LOW
        """
        evidence = finding.evidence
        types = {item.evidence_type for item in evidence}
        if "CONFLICTING" in types or "INSUFFICIENT" in types:
            return "LOW"
        primary = [e for e in evidence if e.evidence_type == "PRIMARY"]
        supporting = [e for e in evidence if e.evidence_type == "SUPPORTING"]
        primary_domains = {e.domain for e in primary if e.domain}
        supporting_domains = {e.domain for e in supporting if e.domain}
        if len(primary) >= 2 and len(primary_domains) >= 2:
            return "HIGH"
        if primary or len(supporting_domains) >= 2:
            return "MODERATE"
        return "LOW"

    @staticmethod
    def _dimensions(findings: list[VerificationFinding]) -> str:
        dims: list[str] = []
        for finding in findings:
            if finding.dimension not in dims:
                dims.append(finding.dimension)
        return ", ".join(dims)

    @staticmethod
    def _corroboration_count(nodes) -> int:
        return sum(1 for n in nodes if n.kind == "factcheck")
