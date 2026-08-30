"""Map a real A -> F engine run into the frontend Investigation contract.

This is the adapter between the engine's phase outputs and the response schema
shared with the frontend (`app/schemas/investigation.py`). It is deliberately a
pure function: no providers, no network, no fixtures — only phase outputs in,
`Investigation` out.

Phase G is implemented and mapped into the ``guidance`` block: evidence-grounded
statements, uncertainties, and the fixed boundary. ``assessment`` always stays
``NO_VERDICT`` — the mapper records what A->G observed and evidenced; it never
declares a post true or false.
"""

from datetime import datetime, timezone

from app.engine.real_run import RealRunOutput
from app.schemas.investigation import (
    ChecklistItem,
    ClaimComponent,
    ContextBlock,
    ContextPoint,
    EvidenceChecklist,
    EvidenceGroups,
    EvidenceGraph,
    EvidenceItem,
    GraphEdge,
    GraphNode,
    GuidanceBlock,
    GuidanceBoundary,
    GuidanceStatement,
    IndependentGroup,
    Investigation,
    Learning,
    LensPublisher,
    LensSource,
    SearchTransparency,
    SourceIndependence,
    TrailNode,
    YourPart,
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

# Engine relationship types -> human-readable edge labels for the graph UI.
RELATIONSHIP_LABELS = {
    "ORIGINAL_MEDIA": "original media",
    "SAME_MEDIA": "same media",
    "DERIVED_FROM": "derived from",
    "REPOST_OF": "reposted as",
    "REPORTS_ON": "reports on",
    "REFERENCES": "references",
    "SYNDICATED_FROM": "syndicated from",
    "CONTRADICTS": "contradicts",
    "CLAIMS": "claims",
}

# Engine context change types -> frontend contract. "same" and "missing" map
# 1:1; the richer drift types are preserved instead of being collapsed into
# "changed", so the UI can show same / changed / missing / added / conflicting /
# unknown distinctly. "mismatch" stays the broad "changed".
CHANGE_TYPE_MAP = {
    "same": "same",
    "missing": "missing",
    "mismatch": "changed",
    "reframing": "reframing",
    "added": "added",
    "unknown": "unknown",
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
                id=node.id,
                url=node.url,
                published=node.published,
                domain=node.domain,
            )
        )
    return out


def _claim_components(run: RealRunOutput) -> list[ClaimComponent]:
    """The atomic parts of the claim, one per investigable dimension.

    Falls back to a field-derived decomposition when Phase B did not populate
    components (older fixture runs), so the contract always carries them.
    """
    if run.structured_claim.components:
        return [
            ClaimComponent(
                id=comp.id,
                dimension=comp.dimension,
                label=comp.label,
                value=comp.value,
                status=comp.status,
            )
            for comp in run.structured_claim.components
        ]
    from app.services.claim_decomposition import decompose_claim

    return [
        ClaimComponent(
            id=comp.id,
            dimension=comp.dimension,
            label=comp.label,
            value=comp.value,
            status=comp.status,
        )
        for comp in decompose_claim(run.structured_claim, run.normalized.type)
    ]


def _evidence_graph(run: RealRunOutput) -> EvidenceGraph:
    """The provenance graph: every node and the edges that connect them.

    This is the interactive graph contract. Unlike the flattened `trail`, it
    keeps node identity, URLs, dates and relationship evidence so the frontend
    can render an actual graph and open an evidence panel per node.
    """
    nodes = [
        GraphNode(
            id=node.id,
            label=node.label or node.domain or "Source",
            kind=node.kind,
            detail=_node_detail(node) or None,
            url=node.url,
            domain=node.domain,
            published=node.published,
            current=node.id == _CURRENT_NODE_ID,
        )
        for node in run.phase_d.trail.nodes
    ]
    edges = [
        GraphEdge(
            from_id=edge.from_id,
            to_id=edge.to_id,
            relationship=edge.relationship,
            label=RELATIONSHIP_LABELS.get(edge.relationship, edge.relationship),
            confidence=edge.confidence,
            evidence=list(edge.evidence),
        )
        for edge in run.phase_d.trail.edges
    ]
    return EvidenceGraph(nodes=nodes, edges=edges)


def _search_transparency(run: RealRunOutput) -> SearchTransparency:
    """How the engine searched: queries, providers, and any fallbacks."""
    providers: list[str] = []
    for source in run.phase_c.sources:
        if source.provider and source.provider not in providers:
            providers.append(source.provider)
    for match in run.image_matches:
        if match.provider and match.provider not in providers:
            providers.append(match.provider)
    return SearchTransparency(
        queries=list(run.phase_c.queries),
        providers=providers,
        notes=list(run.notes) + list(run.phase_c.notes),
        sourceCount=len(run.phase_c.sources),
        imageMatchCount=len(run.image_matches),
    )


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


def _publisher_name(group) -> str:
    if group.note and group.note.startswith("Sources from "):
        return group.note[len("Sources from ") :]
    return group.id


def _independence(run: RealRunOutput) -> SourceIndependence:
    """The Independence Lens + reporting lineages (Independence 2.0).

    Level 1 = every normalized source; Level 2 = the same sources grouped by
    publisher; Level 3 = the distinct publishers that independently
    corroborated the findings; Level 4 = reporting lineages, i.e. sources
    that ultimately derive from the same underlying report. The counts are
    deliberately different and are never conflated.
    """
    sources = run.phase_d.normalized_sources
    groups = run.phase_d.trail.groups

    lens_sources = [
        LensSource(
            name=s.title or s.domain,
            domain=s.domain,
            role=s.role,
            url=s.url,
        )
        for s in sources
    ]

    evidence_by_group: dict[str, set[str]] = {}
    for finding in run.phase_f.findings:
        for item in finding.evidence:
            if item.group_id:
                evidence_by_group.setdefault(item.group_id, set()).add(
                    item.evidence_type
                )

    # A publisher independently corroborates only when it contributed
    # SUPPORTING evidence — the origin's own group and discovery-only listings
    # are not independent confirmations.
    corroborator_ids = {
        group_id
        for group_id, types in evidence_by_group.items()
        if "SUPPORTING" in types
    }

    publishers = [
        LensPublisher(
            publisher=_publisher_name(group),
            sourceCount=len(group.source_ids),
            independent=group.id in corroborator_ids,
        )
        for group in groups
    ]

    corroborators = [
        IndependentGroup(
            publisher=_publisher_name(group),
            evidenceTypes=sorted(evidence_by_group[group.id]),
            note=(
                "Independently corroborates the changes found; its evidence "
                "does not trace back to the original publisher."
            ),
        )
        for group in groups
        if group.id in corroborator_ids
    ]

    from app.services.evidence_intelligence import build_source_lineage

    lineages, lineage_graph = build_source_lineage(run)

    n_sources = len(lens_sources)
    n_publishers = len(publishers)
    n_lineages = len(lineages)
    n_groups = len(corroborators)

    if not run.phase_e.origin_found:
        conclusion = (
            f"{n_sources} source(s) across {n_publishers} publisher(s) and "
            f"{n_lineages} reporting lineage(s) — no source could be verified "
            "as the same media, so no independent corroboration could be "
            "established."
        )
    elif not run.phase_f.findings:
        conclusion = (
            f"{n_sources} source(s) across {n_publishers} publisher(s) and "
            f"{n_lineages} reporting lineage(s) — the context matched the "
            "earliest version, so no independent corroboration was needed."
        )
    elif n_groups == 0:
        conclusion = (
            f"{n_sources} source(s) across {n_publishers} publisher(s) and "
            f"{n_lineages} reporting lineage(s) — but none of them "
            "independently corroborates the changes: the supporting sources "
            "trace back to the original publisher."
        )
    else:
        conclusion = (
            f"{n_sources} source(s) across {n_publishers} publisher(s) and "
            f"{n_lineages} reporting lineage(s) — but only {n_groups} "
            "independent evidence group(s)."
        )

    return SourceIndependence(
        conclusion=conclusion,
        sources=lens_sources,
        publishers=publishers,
        groups=corroborators,
        lineageCount=n_lineages,
        independentGroupCount=n_groups,
        lineages=lineages,
        lineageGraph=lineage_graph,
    )


def _your_part(run: RealRunOutput) -> YourPart:
    your_part = run.phase_g.your_part
    if your_part is None:
        return YourPart(
            headline="Check the claim's facts against an independent source",
            why=(
                "The context evidence is summarized above; the next step is to "
                "check the claim itself against a source you already trust."
            ),
            basis="No Phase G your_part was recorded",
            linksTo="Verify",
        )
    return YourPart(
        headline=your_part.headline,
        why=your_part.why,
        basis=your_part.basis,
        linksTo=your_part.linksTo,
    )


def _checklist(run: RealRunOutput) -> EvidenceChecklist:
    """What we verified vs what we could not verify.

    Conservative by construction: an item is only "verified" when a Phase F
    finding actually carries PRIMARY or SUPPORTING evidence for it. Nothing here
    ever uses "False", "Fake" or "Untrustworthy".
    """
    verified: list[ChecklistItem] = []
    not_verified: list[ChecklistItem] = []

    def _uncertainties(seen: list[ChecklistItem]) -> None:
        existing = {item.text for item in seen}
        for uncertainty in run.phase_g.uncertainties:
            if uncertainty not in existing:
                not_verified.append(
                    ChecklistItem(text=uncertainty, evidence=[], verified=False)
                )

    if not run.phase_e.origin_found:
        not_verified.append(
            ChecklistItem(
                text="We could not verify where or when this media first appeared.",
                evidence=[],
                verified=False,
            )
        )
        _uncertainties(not_verified)
        return EvidenceChecklist(verified=verified, notVerified=not_verified)

    if not run.phase_f.findings:
        origin_labels = [
            node.label
            for node in run.phase_d.trail.nodes
            if node.kind == "origin" and node.label
        ]
        verified.append(
            ChecklistItem(
                text="We verified the media matches the earliest version we found.",
                evidence=origin_labels,
                verified=True,
            )
        )
        _uncertainties(not_verified)
        return EvidenceChecklist(verified=verified, notVerified=not_verified)

    for finding in run.phase_f.findings:
        primary = [e for e in finding.evidence if e.evidence_type == "PRIMARY"]
        supporting = [
            e for e in finding.evidence if e.evidence_type == "SUPPORTING"
        ]
        changed = f"{finding.dimension} changed"
        if finding.original and finding.current:
            changed += f" from '{finding.original}' to '{finding.current}'"
        backed = primary + supporting
        if backed:
            verified.append(
                ChecklistItem(
                    text=f"We verified the {changed}.",
                    evidence=[e.source_label for e in backed if e.source_label],
                    verified=True,
                )
            )
        else:
            not_verified.append(
                ChecklistItem(
                    text=f"We could not find evidence for the {changed}.",
                    evidence=[],
                    verified=False,
                )
            )
        if any(e.evidence_type == "CONFLICTING" for e in finding.evidence):
            not_verified.append(
                ChecklistItem(
                    text=f"Conflicting evidence exists for the {finding.dimension} change.",
                    evidence=[],
                    verified=False,
                )
            )

    _uncertainties(not_verified)
    return EvidenceChecklist(verified=verified, notVerified=not_verified)


def _learning(run: RealRunOutput) -> Learning:
    changes = _changes(run)
    dimensions = ", ".join(c.dimension for c in changes[:4])

    origin = run.phase_e.original
    if not run.phase_e.origin_found:
        what_happened = (
            "We searched for this media across the sources we could find, but "
            "no discovered source could be verified as the same media, so no "
            "reliable earlier version was established."
        )
        why = (
            "Without a verified earlier version, context cannot be compared. "
            "Articles about the same subject are related reading, not evidence "
            "that the media first appeared in a different context."
        )
    else:
        if origin and (origin.date or origin.location or origin.publisher):
            where = " · ".join(
                x for x in (origin.location or "", origin.publisher or "") if x
            )
            when = f" from {origin.date}" if origin.date else ""
            what_happened = (
                f"We found an earlier version of this media{when} ({where}), "
                "compared it with the version you submitted, and attached "
                "evidence to every difference."
            )
        else:
            what_happened = (
                "We traced this claim across the sources we could find and "
                "compared their context with the version you submitted."
            )

        suffix = f": {dimensions}." if dimensions else "."
        why = (
            "The context attached to this media changed between its earliest "
            f"known version and the version you submitted{suffix} We record "
            "and evidence the differences; we do not declare the post false."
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
    if not run.phase_e.origin_found:
        if not run.phase_d.normalized_sources:
            return (
                "This media could not be identified: no sources about it were "
                "found, so its origin and context could not be established."
            )
        return (
            "No reliable origin was found: the sources discovered discuss the "
            "claim, but none could be verified as the same media, so their "
            "context was not compared. Related sources are shown as discovery "
            "only and do not establish provenance."
        )
    count = len(_changes(run))
    return (
        f"{count} contextual difference(s) found between the earliest version of "
        "this media and the version you submitted. Evidence is attached to each "
        "difference; no verdict is issued."
    )


def _guidance(run: RealRunOutput) -> GuidanceBlock:
    guidance = run.phase_g
    return GuidanceBlock(
        statements=[
            GuidanceStatement(
                text=statement.text,
                confidence=statement.confidence,
                basis=statement.basis,
                kind=statement.kind,
            )
            for statement in guidance.statements
        ],
        uncertainties=guidance.uncertainties,
        boundary=GuidanceBoundary(
            no_verdict=guidance.boundary.no_verdict,
            no_intent=guidance.boundary.no_intent,
            significance_is_yours=guidance.boundary.significance_is_yours,
        ),
        guidedQuestion=guidance.guidedQuestion,
        actions=guidance.actions,
    )


def map_run_to_investigation(run: RealRunOutput) -> Investigation:
    """Adapt a finished A -> G engine run into the shared frontend contract."""
    trail = _trail_nodes(run)
    return Investigation(
        id=f"inv-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
        claim=run.structured_claim.claim,
        entities=run.structured_claim.entities,
        assessment="NO_VERDICT",
        assessmentLabel="Context investigation complete",
        contextStatus="COMPARED" if run.phase_e.origin_found else "INSUFFICIENT",
        summary=_summary(run),
        originalSource=_context_block("Earliest version found", run.phase_e.original),
        currentContext=_context_block("The version you submitted", run.phase_e.current),
        changes=_changes(run),
        trail=trail,
        sourceIndependence=_independence(run),
        evidence=_evidence(run),
        learning=_learning(run),
        guidance=_guidance(run),
        yourPart=_your_part(run),
        checklist=_checklist(run),
        claimComponents=_claim_components(run),
        graph=_evidence_graph(run),
        search=_search_transparency(run),
        intelligence=_intelligence(run),
    )


def _intelligence(run: RealRunOutput):
    """The Phase 2 Evidence Intelligence block (DNA, lineage, narrative...)."""
    from app.services.evidence_intelligence import build_evidence_intelligence

    return build_evidence_intelligence(run)
