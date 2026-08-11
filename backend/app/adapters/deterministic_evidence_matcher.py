from datetime import datetime, timezone

from app.domain.phase_f import PhaseFOutput
from app.domain.phase_f_args import PhaseFArgs
from app.domain.phase_d import TrailNode
from app.domain.verification_result import (
    EvidenceItem,
    VerificationFinding,
    VerificationResult,
)


class DeterministicEvidenceMatcher:
    """Phase F implementation: attach evidence to each detected change.

    The origin node is PRIMARY evidence for the original side of every
    detected change; fact-check sources are SUPPORTING corroboration.
    Corroboration is counted per independent publisher group, so a fact-check
    from the origin's own publisher is never treated as an independent
    confirmation. No final verdict is produced.
    """

    def verify(self, args: PhaseFArgs) -> PhaseFOutput:
        trail = args.phase_d_output.trail
        comparisons = args.phase_e_output.comparisons

        group_by_source: dict[str, str] = {
            source_id: group.id
            for group in trail.groups
            for source_id in group.source_ids
        }

        origin = next((n for n in trail.nodes if n.kind == "origin"), None)
        origin_group_id = (
            group_by_source.get(origin.source_id) if origin is not None else None
        )

        corroborators = sorted(
            [n for n in trail.nodes if n.kind == "factcheck"],
            key=lambda n: (n.published or "", n.id),
        )

        findings: list[VerificationFinding] = []
        for comparison in comparisons:
            if comparison.change_type == "same":
                continue
            evidence = self._evidence_for(
                comparison.dimension,
                origin,
                origin_group_id,
                corroborators,
                group_by_source,
            )
            findings.append(
                VerificationFinding(
                    dimension=comparison.dimension,
                    original=comparison.original,
                    current=comparison.current,
                    change_type=comparison.change_type,
                    evidence=evidence,
                    evidence_summary=self._summary(evidence, origin_group_id),
                )
            )

        notes = self._notes(origin, corroborators, origin_group_id, group_by_source)

        return PhaseFOutput(
            findings=findings,
            notes=notes,
            verified_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )

    @staticmethod
    def _evidence_for(
        dimension: str,
        origin: TrailNode | None,
        origin_group_id: str | None,
        corroborators: list[TrailNode],
        group_by_source: dict[str, str],
    ) -> list[EvidenceItem]:
        evidence: list[EvidenceItem] = []
        if origin is not None:
            evidence.append(
                EvidenceItem(
                    source_id=origin.id,
                    source_label=origin.label,
                    domain=origin.domain,
                    evidence_type="PRIMARY",
                    strength="STRONG",
                    supports=[dimension],
                    group_id=origin_group_id,
                )
            )
        for node in corroborators:
            evidence.append(
                EvidenceItem(
                    source_id=node.id,
                    source_label=node.label,
                    domain=node.domain,
                    evidence_type="SUPPORTING",
                    strength="MODERATE",
                    supports=[dimension],
                    group_id=group_by_source.get(node.source_id),
                )
            )
        return evidence

    @staticmethod
    def _summary(evidence: list[EvidenceItem], origin_group_id: str | None) -> str:
        if not evidence:
            return "No supporting evidence found for this change."

        independent = {
            item.group_id
            for item in evidence
            if item.group_id and item.group_id != origin_group_id
        }
        corroborators = [item for item in evidence if item.evidence_type == "SUPPORTING"]
        base = (
            f"{len(corroborators)} corroborating source(s); "
            f"{len(independent)} independent publisher group(s)."
        )
        return base + " The current-side value is not corroborated by any discovered source."

    @staticmethod
    def _notes(
        origin: TrailNode | None,
        corroborators: list[TrailNode],
        origin_group_id: str | None,
        group_by_source: dict[str, str],
    ) -> list[str]:
        notes: list[str] = []
        if origin is None:
            notes.append("No origin node in the trail; cannot attach primary evidence.")
        else:
            notes.append(f"Origin evidence: {origin.label}.")
        notes.append(f"{len(corroborators)} fact-check source(s) found.")

        non_independent = [
            node.label
            for node in corroborators
            if group_by_source.get(node.source_id) == origin_group_id
        ]
        if non_independent:
            notes.append(
                "Sources sharing the origin publisher's group are not counted as "
                f"independent: {', '.join(non_independent)}."
            )
        return notes
