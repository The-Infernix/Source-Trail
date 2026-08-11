"""Map a real A -> F engine run into the frontend Investigation contract.

This is the adapter between the engine's phase outputs and the response schema
shared with the frontend (`app/schemas/investigation.py`). It is deliberately a
pure function: no providers, no network, no fixtures — only phase outputs in,
`Investigation` out.

Phase G is not implemented, so every mapped investigation reports
`assessment="NO_VERDICT"`. The mapper records what A->F observed and evidenced;
it never declares a post true or false.
"""

from datetime import datetime, timezone

from app.engine.real_run import RealRunOutput
from app.schemas.investigation import (
    ContextBlock,
    ContextPoint,
    EvidenceGroups,
    EvidenceItem,
    Investigation,
    Learning,
    PostNode,
    SourceIndependence,
    TrailNode,
)

# Engine trail kinds -> frontend trail kinds. "article" is the frontend's
# closest bucket for fact-checks and neutral publication pages.
KIND_MAP = {
    "origin": "origin",
    "article": "article",
    "factcheck": "article",
    "social": "social",
    "viral": "viral",
    "source": "article",
}

# Engine context change types -> frontend three-value contract.
CHANGE_TYPE_MAP = {
    "same": "same",
    "missing": "missing",
    "mismatch": "changed",
    "reframing": "changed",
    "added": "changed",
    "unknown": "changed",
}

# Claim-metadata nodes (the event itself) are not provenance stops; skip them.
_SKIPPED_KINDS = {"event"}

_CURRENT_NODE_ID = "src_current"


def _ordered_nodes(run: RealRunOutput) -> list:
    """Trail nodes in display order: earliest first, the submitted media last."""
    nodes = [
        n for n in run.phase_d.trail.nodes if n.kind not in _SKIPPED_KINDS
    ]
    current = next((n for n in nodes if n.id == _CURRENT_NODE_ID), None)
    rest = [n for n in nodes if n is not current]
    rest.sort(key=lambda n: (n.published is None, n.published or "", n.label or ""))
    return rest + ([current] if current else [])


def _node_detail(node) -> str:
    return " · ".join(x for x in (node.published or "", node.domain or "") if x)


def _trail_nodes(run: RealRunOutput) -> list[TrailNode]:
    out: list[TrailNode] = []
    for node in _ordered_nodes(run):
        is_current = node.id == _CURRENT_NODE_ID
        out.append(
            TrailNode(
                label=node.label or node.domain or "Source",
                detail=_node_detail(node) or None,
                # The submitted media is what the user actually saw, so it maps
                # to the frontend's "you saw this" stop.
                kind="viral" if is_current else KIND_MAP.get(node.kind, "article"),
            )
        )
    return out


def _context_block(label: str, pair) -> ContextBlock:
    if pair is None:
        return ContextBlock(label=label, date="", location="", caption="", source="")
    return ContextBlock(
        label=pair.label or label,
        date=pair.date or "",
        location=pair.location or "",
        caption=pair.caption or "",
        source=pair.publisher or "",
    )


def _changes(run: RealRunOutput) -> list[ContextPoint]:
    out: list[ContextPoint] = []
    for comparison in run.phase_e.comparisons:
        change_type = CHANGE_TYPE_MAP.get(comparison.change_type, "changed")
        if change_type == "same":
            continue
        out.append(
            ContextPoint(
                dimension=comparison.dimension,
                original=comparison.original or "",
                current=comparison.current or "",
                type=change_type,
            )
        )
    return out


def _evidence(run: RealRunOutput) -> EvidenceGroups:
    url_by_id = {n.id: n.url for n in run.phase_d.trail.nodes}
    primary: list[EvidenceItem] = []
    supporting: list[EvidenceItem] = []
    conflicting: list[EvidenceItem] = []
    for finding in run.phase_f.findings:
        for item in finding.evidence:
            entry = EvidenceItem(
                title=item.source_label,
                description=finding.evidence_summary
                or f"Evidence for the detected change in {finding.dimension}.",
                source=item.domain,
                url=url_by_id.get(item.source_id),
            )
            if item.evidence_type == "PRIMARY":
                primary.append(entry)
            elif item.evidence_type == "CONFLICTING":
                conflicting.append(entry)
            else:  # SUPPORTING and INSUFFICIENT corroborate the observation.
                supporting.append(entry)
    return EvidenceGroups(primary=primary, supporting=supporting, conflicting=conflicting)


def _independence(run: RealRunOutput, nodes: list[TrailNode]) -> SourceIndependence:
    sources = run.phase_d.normalized_sources
    domains = {s.domain for s in sources if s.domain}
    conclusion = (
        f"{len(sources)} source(s) connected on the trail across "
        f"{len(domains)} distinct domain(s). Distinct sources are not automatic "
        "independent confirmations — several can trace back to the same origin."
    )
    posts = [
        PostNode(name=node.label, note=node.detail or "Connected on the trail")
        for node in nodes
    ]
    return SourceIndependence(conclusion=conclusion, posts=posts)


def _learning(run: RealRunOutput) -> Learning:
    changes = _changes(run)
    dimensions = ", ".join(c.dimension for c in changes[:4])

    origin = run.phase_e.original
    if origin and (origin.date or origin.location or origin.publisher):
        where = " · ".join(
            x for x in (origin.location or "", origin.publisher or "") if x
        )
        when = f" from {origin.date}" if origin.date else ""
        what_happened = (
            f"We found an earlier version of this media{when} ({where}), "
            "compared it with the version you submitted, and attached evidence "
            "to every difference."
        )
    else:
        what_happened = (
            "We traced this claim across the sources we could find and compared "
            "their context with the version you submitted."
        )

    suffix = f": {dimensions}." if dimensions else "."
    why = (
        "The context attached to this media changed between its earliest known "
        f"version and the version you submitted{suffix} We record and evidence "
        "the differences; we do not declare the post false."
    )

    techniques = ["Source tracing", "Context comparison", "Evidence verification"]
    if run.normalized.visual_reference or run.image_matches:
        techniques.insert(0, "Reverse-image search")

    return Learning(
        whatHappened=what_happened,
        whyMisleading=why,
        techniques=techniques,
        takeaway=(
            "An earlier version of media does not by itself validate the claim "
            "attached to it."
        ),
        nextTime="Ask: where did this media first appear, and in what context?",
    )


def _summary(run: RealRunOutput) -> str:
    count = len(_changes(run))
    return (
        f"{count} contextual difference(s) found between the earliest version of "
        "this media and the version you submitted. Evidence is attached to each "
        "difference; no verdict is issued."
    )


def map_run_to_investigation(run: RealRunOutput) -> Investigation:
    """Adapt a finished A -> F run into the shared frontend contract."""
    trail = _trail_nodes(run)
    return Investigation(
        id=f"inv-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
        claim=run.structured_claim.claim,
        entities=run.structured_claim.entities,
        assessment="NO_VERDICT",
        assessmentLabel="Context investigation complete",
        summary=_summary(run),
        originalSource=_context_block("Earliest version found", run.phase_e.original),
        currentContext=_context_block("The version you submitted", run.phase_e.current),
        changes=_changes(run),
        trail=trail,
        sourceIndependence=_independence(run, trail),
        evidence=_evidence(run),
        learning=_learning(run),
    )
