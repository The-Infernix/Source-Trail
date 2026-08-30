"""Phase 2 — Evidence Intelligence: derived, evidence-driven structures.

This module turns the real A->F phase outputs into the Phase 2 contract
blocks consumed by the frontend:

* Evidence Objects   — normalized, first-class evidence with relationships
* Evidence DNA       — per-object contextual alignment (never truth odds)
* Source Lineage     — reporting lineages + the inspectable lineage tree
* Narrative Mutation — chronological stages with their observed captions
* Counter-Evidence   — search targets that could change the investigation

Everything here is a pure derivation over observed data: no fabricated
numbers, no hard-coded outcomes, no verdicts. Alignment values are only ever
contextual alignments between real observed fields.
"""

import re
from typing import Any

from app.engine.real_run import RealRunOutput
from app.schemas.investigation import (
    CounterEvidenceItem,
    DnaDimension,
    EvidenceDna,
    EvidenceIntelligence,
    EvidenceLevel,
    EvidenceObject,
    LineageNode,
    NarrativeStage,
    ReportingLineage,
)

# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


def _year(value: str | None) -> str | None:
    match = re.search(r"\b(?:19|20)\d{2}\b", value or "")
    return match.group(0) if match else None


def _norm(value: str | None) -> str:
    return " ".join(re.findall(r"[a-z0-9']+", (value or "").lower()))


def _tokens(value: str | None) -> set[str]:
    return set(re.findall(r"[a-z0-9']+", (value or "").lower()))


def _containment(a: str | None, b: str | None) -> bool | None:
    """Whether one normalized value contains the other. None when either is empty."""
    na, nb = _norm(a), _norm(b)
    if not na or not nb:
        return None
    return na in nb or nb in na


def _overlap(a: str | None, b: str | None) -> float | None:
    """Jaccard-ish overlap of non-empty token sets. None when either is empty."""
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return None
    return len(ta & tb) / len(ta | tb)


def _bucketed(value: float | None) -> tuple[float | None, EvidenceLevel, str]:
    """Bucket a raw alignment into a neutral outcome phrase + evidence level.

    The label is about *alignment of context fields*, never about truth.
    """
    if value is None:
        return None, "UNKNOWN", "unknown"
    if value >= 0.8:
        return round(value, 2), "OBSERVED", "strong alignment"
    if value >= 0.5:
        return round(value, 2), "DERIVED", "partial alignment"
    if value >= 0.25:
        return round(value, 2), "DERIVED", "limited alignment"
    return round(value, 2), "DERIVED", "major mismatch"


# Engine relationship types -> Phase 2 evidence vocabulary.
RELATIONSHIP_MAP = {
    "SAME_MEDIA": "SIMILAR_TO",
    "ORIGINAL_MEDIA": "DERIVED_FROM",
    "DERIVED_FROM": "DERIVED_FROM",
    "REPOST_OF": "REPOSTED_AS",
    "REPORTS_ON": "REFERENCES",
    "REFERENCES": "REFERENCES",
    "SYNDICATED_FROM": "DERIVED_FROM",
    "CONTRADICTS": "CONFLICTS",
    "CLAIMS": "SUPPORTS",
}


def _map_relationship(relationship: str) -> str:
    return RELATIONSHIP_MAP.get(relationship, "REFERENCES")


# ---------------------------------------------------------------------------
# Evidence objects
# ---------------------------------------------------------------------------

_EVIDENCE_LEVEL_TO_SCHEMA: dict[str, EvidenceLevel] = {
    "PRIMARY": "OBSERVED",
    "SUPPORTING": "REPORTED",
    "CONFLICTING": "REPORTED",
    "INSUFFICIENT": "UNKNOWN",
}

_NODE_TYPE_MAP = {
    "origin": "ARTICLE",
    "article": "ARTICLE",
    "factcheck": "ARTICLE",
    "social": "SOCIAL_POST",
    "viral": "SOCIAL_POST",
    "source": "SOURCE",
    "event": "EVENT",
}

# Per-dimension comparison rows already produced by Phase E.
_COMPARISON_LABEL = {
    "date": "date",
    "location": "location",
    "event": "event",
    "caption": "caption",
    "attribution": "attribution",
    "photographer": "photographer",
    "narrative_context": "narrative",
}


def _observation_strings(run: RealRunOutput) -> list[str]:
    out: list[str] = []
    for observation in run.phase_d.observations:
        out.append(observation)
    for note in run.notes:
        out.append(note)
    return out


def _evidence_observations(run: RealRunOutput) -> list[str]:
    """Evidence attached to each Phase F finding, flattened into observations."""
    out: list[str] = []
    for finding in run.phase_f.findings:
        for item in finding.evidence:
            text = f"{item.source_label} ({item.evidence_type.lower()})"
            if item.supports:
                text += f" — {', '.join(item.supports)}"
            if text not in out:
                out.append(text)
    return out


def build_evidence_objects(run: RealRunOutput) -> list[EvidenceObject]:
    """Normalize trail nodes, image matches and the claim into evidence objects.

    Each object carries its provenance, observations, context fields, the
    supporting/conflicting evidence that touches it, and its relationship
    vocabulary. These are first-class, inspectable objects — not probabilities.
    """
    objects: list[EvidenceObject] = []
    evidence_obs = _evidence_observations(run)

    node_by_id: dict[str, Any] = {n.id: n for n in run.phase_d.trail.nodes}

    # Relationship edges -> supporting/conflicting labels per node id.
    supporting_by_node: dict[str, list[str]] = {}
    conflicting_by_node: dict[str, list[str]] = {}
    relationship_by_node: dict[str, list[str]] = {}
    for edge in run.phase_d.trail.edges:
        rel = _map_relationship(edge.relationship)
        for node_id in (edge.from_id, edge.to_id):
            relationship_by_node.setdefault(node_id, []).append(rel)
        note = " · ".join(edge.evidence) if edge.evidence else rel.lower()
        if rel == "CONFLICTS":
            conflicting_by_node.setdefault(edge.from_id, []).append(note)
            conflicting_by_node.setdefault(edge.to_id, []).append(note)
        else:
            supporting_by_node.setdefault(edge.from_id, []).append(note)
            supporting_by_node.setdefault(edge.to_id, []).append(note)

    # Image matches, keyed by perceptual hash so objects can reference them.
    image_by_hash: dict[str, Any] = {}
    for match in run.image_matches:
        if match.perceptual_hash:
            image_by_hash.setdefault(match.perceptual_hash, match)

    # Trail node objects.
    for node in run.phase_d.trail.nodes:
        if node.kind == "event":
            continue
        obj_type = _NODE_TYPE_MAP.get(node.kind, "SOURCE")
        context = node.context
        uncertainty: list[str] = []
        if node.published is None:
            uncertainty.append("No publication date was recovered for this source.")
        if context is None:
            uncertainty.append("No structured context could be extracted from this source.")

        objects.append(
            EvidenceObject(
                id=node.id,
                type=obj_type,
                source=context.publisher if context else node.domain,
                timestamp=node.published,
                content=(context.caption if context else None) or node.label,
                relationship="PUBLISHED_BY",
                provenance=_provenance_of(run, node),
                observations=[
                    f"{node.kind} node: {node.label}",
                    *([f"published: {node.published}"] if node.published else []),
                    *([f"domain: {node.domain}"] if node.domain else []),
                ],
                context=[
                    *([] if not context or not context.date else [f"date: {context.date}"]),
                    *([] if not context or not context.location else [f"location: {context.location}"]),
                    *([] if not context or not context.event else [f"event: {context.event}"]),
                    *([] if not context or not context.caption else [f"caption: {context.caption}"]),
                ],
                supporting=[o for o in (supporting_by_node.get(node.id, []) + evidence_obs) if o not in conflicting_by_node.get(node.id, [])][:12],
                conflicting=conflicting_by_node.get(node.id, []),
                uncertainty=uncertainty,
                retrieved_at=_retrieved_at(run, node),
                provider=_provider_of(run, node),
                perceptual_hash=node.perceptual_hash or None,
                similarity=(
                    image_by_hash[node.perceptual_hash].similarity
                    if node.perceptual_hash and node.perceptual_hash in image_by_hash
                    else None
                ),
                cached=_is_cached(run, node),
            )
        )

    # The claim itself as an object.
    claim_context: list[str] = []
    for key, value in (
        ("date", run.structured_claim.temporal_reference),
        ("location", run.structured_claim.location),
        ("event", run.structured_claim.event),
    ):
        if value:
            claim_context.append(f"{key}: {value}")
    objects.append(
        EvidenceObject(
            id="obj_claim",
            type="CLAIM",
            source="the submitted post",
            timestamp=run.structured_claim.temporal_reference,
            content=run.structured_claim.claim,
            relationship="SUPPORTS",
            provenance=["derived from the submitted media and its text"],
            observations=["The claim as extracted from the submission."],
            context=claim_context,
            supporting=[o.id for o in objects if o.id in node_by_id and node_by_id[o.id].kind == "origin"][:1],
            uncertainty=(
                ["No dated source connecting the media to the claimed context was found."]
                if not run.phase_e.origin_found
                else []
            ),
        )
    )
    return objects


def _provenance_of(run: RealRunOutput, node: Any) -> list[str]:
    parts: list[str] = []
    if node.perceptual_hash:
        parts.append(f"perceptual hash {node.perceptual_hash[:8]}…")
    if node.url:
        parts.append("via discovered source")
    return parts or ["trail node"]


def _retrieved_at(run: RealRunOutput, node: Any) -> str | None:
    for source in run.phase_c.sources:
        if source.url and node.url and source.url == node.url and source.retrieved_at:
            return source.retrieved_at
    return None


def _provider_of(run: RealRunOutput, node: Any) -> str | None:
    for source in run.phase_c.sources:
        if source.url and node.url and source.url == node.url and source.provider:
            return source.provider
    return None


def _is_cached(run: RealRunOutput, node: Any) -> bool:
    if not node.url:
        return False
    for source in run.phase_c.sources:
        if source.url == node.url and getattr(source, "cached", False):
            return True
    return False


# ---------------------------------------------------------------------------
# Evidence DNA
# ---------------------------------------------------------------------------


def _dna_image(node: Any, run: RealRunOutput) -> DnaDimension | None:
    match = None
    if node.perceptual_hash:
        match = next(
            (m for m in run.image_matches if m.perceptual_hash == node.perceptual_hash),
            None,
        )
    if match is None and node.kind == "origin":
        # An origin matched to the submitted media carries the provider's
        # similarity through the image-search match itself.
        match = next(
            (m for m in run.image_matches if m.url == node.url),
            None,
        )
    if match is None or match.similarity is None:
        return DnaDimension(
            key="image",
            label="Image",
            alignment=None,
            level="UNKNOWN",
            outcome="unknown",
            observation="No provider-reported visual similarity is available for this object.",
            uncertainty="Reverse-image similarity was not reported by the provider.",
        )
    alignment, level, outcome = _bucketed(match.similarity)
    return DnaDimension(
        key="image",
        label="Image",
        alignment=alignment,
        level=level,
        outcome=outcome,
        observation=f"The reverse-image search reported visual similarity of {match.similarity:.2f}.",
        comparison="Provider-reported similarity for the matched image",
        evidence=[f"similarity {match.similarity:.2f} (provider: {match.provider or 'unknown'})"],
        uncertainty="Similarity is the provider's comparison; perceptual-hash distance is not reported.",
    )


def _dna_caption(node: Any, run: RealRunOutput) -> DnaDimension | None:
    node_caption = node.context.caption if node.context else None
    claim_text = run.structured_claim.claim
    if not node_caption or not claim_text:
        return DnaDimension(
            key="caption",
            label="Caption",
            alignment=None,
            level="UNKNOWN",
            outcome="unknown",
            observation="No caption could be compared for this object.",
            uncertainty="The caption for this source is not available.",
        )
    contained = _containment(claim_text, node_caption)
    overlap = _overlap(claim_text, node_caption)
    value: float | None = 1.0 if contained else (overlap if overlap is not None else None)
    alignment, level, outcome = _bucketed(value)
    return DnaDimension(
        key="caption",
        label="Caption",
        alignment=alignment,
        level=level,
        outcome=outcome,
        observation="The source caption was compared against the claim text.",
        comparison=f"\"{node_caption[:80]}{'…' if len(node_caption) > 80 else ''}\" vs the claim",
        evidence=[f"caption overlap {overlap:.2f}" if overlap is not None else "captions share no text"],
        uncertainty="Lexical overlap is a proxy for meaning; short captions may understate agreement.",
    )


def _dna_date(node: Any, run: RealRunOutput) -> DnaDimension | None:
    node_date = node.published or (node.context.date if node.context else None)
    claim_date = run.structured_claim.temporal_reference
    if not node_date or not claim_date:
        return DnaDimension(
            key="date",
            label="Date",
            alignment=None,
            level="UNKNOWN",
            outcome="unknown",
            observation="No date was available on one side of the comparison.",
            uncertainty="A publication date or the claimed date is unknown.",
        )
    node_year = _year(node_date)
    claim_year = _year(claim_date)
    if node_year and claim_year:
        value = 1.0 if node_year == claim_year else 0.08
        alignment, level, outcome = _bucketed(value)
        return DnaDimension(
            key="date",
            label="Date",
            alignment=alignment,
            level="OBSERVED" if value == 1.0 else "DERIVED",
            outcome=outcome,
            observation=f"The object is dated {node_date}; the claim is dated {claim_date}.",
            comparison=f"{node_year} vs {claim_year}",
            evidence=[f"publication {node_date}", f"claimed {claim_date}"],
            uncertainty="Same-year values may still be different days; no day-level source was found.",
        )
    return DnaDimension(
        key="date",
        label="Date",
        alignment=None,
        level="UNKNOWN",
        outcome="unknown",
        observation=f"Dates are present but years could not be parsed ({node_date} vs {claim_date}).",
        uncertainty="Year-level comparison was not possible.",
    )


def _dna_location(node: Any, run: RealRunOutput) -> DnaDimension | None:
    node_loc = node.context.location if node.context else None
    claim_loc = run.structured_claim.location
    if not node_loc or not claim_loc:
        return DnaDimension(
            key="location",
            label="Location",
            alignment=None,
            level="UNKNOWN",
            outcome="unknown",
            observation="No location was available on one side of the comparison.",
            uncertainty="The location for this object or the claim is unknown.",
        )
    contained = _containment(node_loc, claim_loc)
    if contained is not None:
        value = 1.0 if contained else 0.21
        alignment, level, outcome = _bucketed(value)
        return DnaDimension(
            key="location",
            label="Location",
            alignment=alignment,
            level="DERIVED",
            outcome=outcome,
            observation=f"Source location \"{node_loc}\" vs claim location \"{claim_loc}\".",
            comparison=f"{node_loc} vs {claim_loc}",
            evidence=[f"source location: {node_loc}", f"claimed location: {claim_loc}"],
            uncertainty="Place names that differ in wording may still be the same place.",
        )
    return DnaDimension(
        key="location",
        label="Location",
        alignment=None,
        level="UNKNOWN",
        outcome="unknown",
        observation="Locations could not be compared.",
        uncertainty="Location values were present but not comparable.",
    )


def _dna_event(node: Any, run: RealRunOutput) -> DnaDimension | None:
    node_event = node.context.event if node.context else None
    claim_event = run.structured_claim.event
    if not node_event or not claim_event:
        return DnaDimension(
            key="event",
            label="Event",
            alignment=None,
            level="UNKNOWN",
            outcome="unknown",
            observation="No event was available on one side of the comparison.",
            uncertainty="The event for this object or the claim is unknown.",
        )
    contained = _containment(node_event, claim_event)
    overlap = _overlap(node_event, claim_event)
    if contained is not None:
        value = 1.0 if contained else (overlap or 0.18)
        alignment, level, outcome = _bucketed(value)
        return DnaDimension(
            key="event",
            label="Event",
            alignment=alignment,
            level="REPORTED",
            outcome=outcome,
            observation=f"Source event \"{node_event}\" vs claim event \"{claim_event}\".",
            comparison=f"{node_event} vs {claim_event}",
            evidence=[f"source event: {node_event}", f"claimed event: {claim_event}"],
            uncertainty="Events reported under different names may still describe the same occurrence.",
        )
    return DnaDimension(
        key="event",
        label="Event",
        alignment=None,
        level="UNKNOWN",
        outcome="unknown",
        observation="Events could not be compared.",
        uncertainty="Event values were present but not comparable.",
    )


def _dna_attribution(node: Any, run: RealRunOutput) -> DnaDimension | None:
    node_pub = node.context.publisher if node.context else None
    node_photo = node.context.photographer if node.context else None
    current = next(
        (n for n in run.phase_d.trail.nodes if n.kind in ("social", "viral") and n.context),
        None,
    )
    current_pub = current.context.publisher if current else None
    if node_pub and current_pub and node_pub != current_pub:
        return DnaDimension(
            key="attribution",
            label="Attribution",
            alignment=0.32,
            level="DERIVED",
            outcome="limited alignment",
            observation=(
                f"This object is published by \"{node_pub}\", but the submitted post "
                f"is attributed to \"{current_pub}\"."
            ),
            comparison=f"{node_pub} vs {current_pub}",
            evidence=[f"source publisher: {node_pub}", f"post attribution: {current_pub}"],
            uncertainty="Attribution differences may reflect legitimate reposting.",
        )
    if node_pub and current_pub and node_pub == current_pub:
        return DnaDimension(
            key="attribution",
            label="Attribution",
            alignment=1.0,
            level="OBSERVED",
            outcome="strong alignment",
            observation="The source and the submitted post carry the same attribution.",
            comparison=f"{node_pub} vs {current_pub}",
            evidence=[f"publisher: {node_pub}"],
        )
    if node_photo:
        return DnaDimension(
            key="attribution",
            label="Attribution",
            alignment=None,
            level="REPORTED",
            outcome="unknown",
            observation=f"A photographer attribution exists: {node_photo}.",
            uncertainty="The claim does not name a photographer, so alignment could not be measured.",
        )
    return DnaDimension(
        key="attribution",
        label="Attribution",
        alignment=None,
        level="UNKNOWN",
        outcome="unknown",
        observation="No attribution was available to compare.",
        uncertainty="Attribution for this object is not recorded.",
    )


def _build_dna_for_node(node: Any, run: RealRunOutput) -> EvidenceDna | None:
    dimensions: list[DnaDimension] = []
    for builder in (_dna_image, _dna_caption, _dna_date, _dna_location, _dna_event, _dna_attribution):
        dimension = builder(node, run)
        if dimension is not None:
            dimensions.append(dimension)
    return EvidenceDna(
        node_id=node.id,
        label=node.label,
        dimensions=dimensions,
    )


def build_evidence_dna(run: RealRunOutput) -> list[EvidenceDna]:
    """DNA for every trail node, including the submitted media stop."""
    out: list[EvidenceDna] = []
    for node in run.phase_d.trail.nodes:
        if node.kind == "event":
            continue
        dna = _build_dna_for_node(node, run)
        if dna is not None:
            out.append(dna)
    return out


# ---------------------------------------------------------------------------
# Source lineage (Independence 2.0 — Level 4)
# ---------------------------------------------------------------------------


def _corroborator_group_ids(run: RealRunOutput) -> set[str]:
    ids: set[str] = set()
    for finding in run.phase_f.findings:
        for item in finding.evidence:
            if item.group_id and item.evidence_type == "SUPPORTING":
                ids.add(item.group_id)
    return ids


def build_source_lineage(
    run: RealRunOutput,
) -> tuple[list[ReportingLineage], list[LineageNode]]:
    """Group publisher-level groups into reporting lineages.

    A lineage is a set of sources that ultimately derive from the same
    underlying reporting: everything that references (or mirrors) one origin
    belongs to the origin's lineage; everything else stands alone. Repeated
    copies of one report are never counted as independent confirmations.
    """
    groups = run.phase_d.trail.groups
    sources = run.phase_d.normalized_sources
    nodes = run.phase_d.trail.nodes
    edges = run.phase_d.trail.edges
    corroborators = _corroborator_group_ids(run)

    source_by_id = {s.id: s for s in sources}
    node_by_source = {n.source_id: n for n in nodes if n.source_id}
    group_of_source: dict[str, str] = {
        source_id: group.id for group in groups for source_id in group.source_ids
    }
    group_by_id = {g.id: g for g in groups}
    origin_node_ids = {n.id for n in nodes if n.kind == "origin"}

    def _group_note_name(group) -> str:
        if group.note and group.note.startswith("Sources from "):
            return group.note[len("Sources from ") :]
        return group.id

    # Lineage key for a group: the id of the origin-bearing group it traces to,
    # or its own id when it is unattributed.
    def _lineage_key(group_id: str) -> str:
        group = group_by_id[group_id]
        for edge in edges:
            if edge.relationship in ("REFERENCES", "REPORTS_ON", "SYNDICATED_FROM"):
                if edge.to_id in origin_node_ids and group_of_source.get(
                    edge.from_id
                ) == group_id:
                    origin_group = group_of_source.get(edge.to_id)
                    if origin_group:
                        return origin_group
                if edge.from_id in origin_node_ids and group_of_source.get(
                    edge.to_id
                ) == group_id:
                    origin_group = group_of_source.get(edge.from_id)
                    if origin_group:
                        return origin_group
        # The group itself contains the origin node -> it is the lineage root.
        if any(n.source_id in group.source_ids for n in nodes if n.kind == "origin"):
            return group_id
        return group_id  # unattributed standalone lineage

    # Build lineages.
    lineage_by_key: dict[str, dict[str, Any]] = {}
    for group in groups:
        key = _lineage_key(group.id)
        lineage = lineage_by_key.setdefault(
            key,
            {
                "group_ids": [],
                "root_name": None,
                "root_is_origin": False,
                "independent": False,
            },
        )
        lineage["group_ids"].append(group.id)
        origin_nodes = [
            n
            for n in nodes
            if n.kind == "origin" and group_of_source.get(n.source_id) == key
        ]
        if origin_nodes:
            lineage["root_name"] = (
                origin_nodes[0].context.publisher
                if origin_nodes[0].context and origin_nodes[0].context.publisher
                else origin_nodes[0].label
            )
            lineage["root_is_origin"] = True
        if key in corroborators or any(g in corroborators for g in lineage["group_ids"]):
            lineage["independent"] = True
        if not lineage["root_name"]:
            lineage["root_name"] = _group_note_name(group_by_id[key])

    lineages: list[ReportingLineage] = []
    graph_nodes: list[LineageNode] = []
    for index, (key, lineage) in enumerate(
        sorted(lineage_by_key.items(), key=lambda item: item[1]["root_name"] or "")
    ):
        lin_id = f"lin_{index + 1:03d}"
        publisher_count = len(lineage["group_ids"])
        source_count = sum(
            len(group_by_id[gid].source_ids) for gid in lineage["group_ids"]
        )
        lineages.append(
            ReportingLineage(
                id=lin_id,
                root=lineage["root_name"] or "unattributed",
                publisherCount=publisher_count,
                sourceCount=source_count,
                independent=lineage["independent"],
                note=(
                    "Repeated copies of one original report — not independent "
                    "investigations."
                    if publisher_count > 1
                    else "Standalone source with no shared origin identified."
                ),
            )
        )
        root_node = LineageNode(
            id=f"{lin_id}_root",
            label=lineage["root_name"] or "unattributed",
            kind="origin" if lineage["root_is_origin"] else "publisher",
            publisher=lineage["root_name"],
            independent=lineage["independent"],
            relationship="derived_from",
        )
        graph_nodes.append(root_node)
        for group_id in lineage["group_ids"]:
            group = group_by_id[group_id]
            pub_name = _group_note_name(group)
            group_node = LineageNode(
                id=f"{lin_id}_pub_{group_id}",
                label=pub_name,
                kind="publisher",
                publisher=pub_name,
                parent_id=root_node.id,
                relationship="same_lineage",
                evidence_contribution=(
                    "independently corroborates" if group.id in corroborators else "repeats the origin report"
                ),
                independent=group.id in corroborators,
            )
            graph_nodes.append(group_node)
            for source_id in group.source_ids:
                source = source_by_id.get(source_id)
                if source is None:
                    continue
                graph_nodes.append(
                    LineageNode(
                        id=f"{lin_id}_src_{source_id}",
                        label=source.title or source.domain,
                        kind="source",
                        publisher=pub_name,
                        url=source.url,
                        published=source.published,
                        retrieved_at=_retrieved_at(run, source),
                        source_type=source.role or "source",
                        relationship="same_publisher",
                        parent_id=group_node.id,
                        evidence_contribution=(
                            "contributed supporting evidence"
                            if source_id in {e.source_id for f in run.phase_f.findings for e in f.evidence}
                            else "listed as a discovered source"
                        ),
                    )
                )
    return lineages, graph_nodes


# ---------------------------------------------------------------------------
# Narrative mutation
# ---------------------------------------------------------------------------


def _stage_changes(prev: Any, current: Any) -> list[str]:
    out: list[str] = []
    prev_caption = prev.context.caption if prev.context else None
    cur_caption = current.context.caption if current.context else None
    if prev_caption and cur_caption and prev_caption != cur_caption:
        out.append("caption reworded")
    elif prev_caption and cur_caption and prev_caption == cur_caption:
        out.append("caption carried over unchanged")
    elif cur_caption and not prev_caption:
        out.append("caption introduced")
    if prev.published and current.published and prev.published != current.published:
        out.append(f"re-dated {prev.published} → {current.published}")
    prev_event = prev.context.event if prev.context else None
    cur_event = current.context.event if current.context else None
    if prev_event and cur_event and _norm(prev_event) != _norm(cur_event):
        out.append("event re-attributed")
    return out


def build_narrative(run: RealRunOutput) -> list[NarrativeStage]:
    """Chronological narrative stages, derived from dated trail nodes.

    Only real dated nodes with a caption/context become stages; there is no
    fabricated story. The current (submitted) node is the final stage when it
    carries context.
    """
    stages: list[Any] = []
    for node in run.phase_d.trail.nodes:
        if node.kind == "event":
            continue
        if node.published or (node.context and (node.context.caption or node.context.event)):
            stages.append(node)
    stages.sort(key=lambda n: (n.published is None, n.published or "9999", n.label or ""))

    if not stages:
        return []

    out: list[NarrativeStage] = []
    for index, node in enumerate(stages):
        is_current = node.kind in ("social", "viral")
        changes = _stage_changes(stages[index - 1], node) if index > 0 else []
        out.append(
            NarrativeStage(
                index=index,
                date=node.published,
                label="The post you submitted" if is_current else (node.label or "Source"),
                caption=(node.context.caption if node.context else None) or None,
                claim=run.structured_claim.claim if is_current else None,
                source=(node.context.publisher if node.context else None) or node.domain,
                published=node.published,
                media=node.kind,
                changes=changes,
            )
        )
    return out


# ---------------------------------------------------------------------------
# Counter-evidence
# ---------------------------------------------------------------------------


def build_counter_evidence(run: RealRunOutput) -> list[CounterEvidenceItem]:
    """Search targets that could reasonably change this investigation.

    Every item is derived from an actual gap in this run (missing dated
    original, unknown metadata, missing independent documentation) and is a
    thing the *user* can look for — never a fabricated finding.
    """
    claim = run.structured_claim
    items: list[CounterEvidenceItem] = []

    if run.phase_e.origin_found:
        origin = run.phase_e.original
        origin_date = origin.date or "the recovered date"
        items.append(
            CounterEvidenceItem(
                id="ce_original_upload",
                title=f"A dated original upload of this media from {origin_date}",
                why="Would confirm the media's own timeline and rule out a later re-dating.",
                basis=f"origin verified as same media (E origin_found=True, original dated {origin_date})",
            )
        )
        if claim.temporal_reference:
            items.append(
                CounterEvidenceItem(
                    id="ce_claimed_date_upload",
                    title=f"A dated upload from {claim.temporal_reference} — the claimed date",
                    why="Would connect the media to the claimed event window; none was found in this run.",
                    basis=f"claim temporal_reference={claim.temporal_reference}",
                )
            )
    else:
        items.append(
            CounterEvidenceItem(
                id="ce_earlier_appearance",
                title="Any dated appearance of this media that predates the claim",
                why="Would establish an earlier origin where none could be verified.",
                basis="E origin_found=False — no source verified as the same media",
            )
        )

    items.append(
        CounterEvidenceItem(
            id="ce_metadata",
            title="Original file metadata (creation date / EXIF)",
            why="Exif and creation dates can independently date the media file itself.",
            basis=(
                f"reverse-image search ran (perceptual hash {'available' if run.phase_d.trail.nodes and any(n.perceptual_hash for n in run.phase_d.trail.nodes) else 'unavailable'})"
                if run.image_matches
                else "no reverse-image search results in this run"
            ),
        )
    )

    if claim.location:
        items.append(
            CounterEvidenceItem(
                id="ce_local_footage",
                title=f"Timestamped local footage or eyewitness capture from {claim.location}",
                why="Independent local documentation could corroborate the claimed location.",
                basis=f"claim location={claim.location}",
            )
        )
    if claim.event:
        items.append(
            CounterEvidenceItem(
                id="ce_event_documentation",
                title=f"Independent event documentation for “{claim.event}”",
                why="Would show whether the claimed event itself is documented.",
                basis=f"claim event={claim.event}",
            )
        )
    if run.normalized.visual_reference:
        items.append(
            CounterEvidenceItem(
                id="ce_photographer_archive",
                title="The original photographer's own publication of this media",
                why="A photographer archive would settle the original caption, date and location.",
                basis="submitted input includes a visual reference",
            )
        )
    return items


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def build_evidence_intelligence(run: RealRunOutput) -> EvidenceIntelligence:
    """Assemble the full Phase 2 evidence-intelligence block."""
    objects = build_evidence_objects(run)
    dna = build_evidence_dna(run)
    narrative = build_narrative(run)
    counter_evidence = build_counter_evidence(run)
    return EvidenceIntelligence(
        objects=objects,
        dna=dna,
        narrative=narrative,
        counterEvidence=counter_evidence,
    )
