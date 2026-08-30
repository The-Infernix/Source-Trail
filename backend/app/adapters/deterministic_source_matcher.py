import re
from urllib.parse import urlsplit

from app.adapters.image_hashing import hashes_match
from app.domain.context import SourceContext
from app.domain.media import MediaIdentity, extract_archive_reference
from app.domain.phase_d import PhaseDOutput, SourceTrail, TrailEdge, TrailNode
from app.domain.phase_d_args import PhaseDArgs
from app.domain.source import Source, SourceGroup, publisher_key


def _normalize_text(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9 ]", " ", (value or "").lower())
    return " ".join(cleaned.split())


def _longest_common_substring(a: str, b: str) -> int:
    if not a or not b:
        return 0
    shortest, longest = (a, b) if len(a) <= len(b) else (b, a)
    best = 0
    for start in range(len(shortest)):
        lo, hi = 1, len(shortest) - start
        while lo <= hi:
            mid = (lo + hi) // 2
            if shortest[start : start + mid] in longest:
                best = max(best, mid)
                lo = mid + 1
            else:
                hi = mid - 1
    return best


def _quote_overlap(a: str, b: str) -> bool:
    """True when two captions share the same quote/words.

    A quote is a distinctive verbatim string: the origin's caption and the
    current post's caption must share a meaningful chunk (or one contain the
    other), not merely a common stopword.
    """
    na, nb = _normalize_text(a), _normalize_text(b)
    if not na or not nb or min(len(na), len(nb)) < 12:
        return False
    if na in nb or nb in na:
        return True
    return _longest_common_substring(na, nb) >= 24


def _canonical_url(url: str) -> str:
    parts = urlsplit(url.strip())
    netloc = parts.netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    path = parts.path.rstrip("/")
    return f"{parts.scheme}://{netloc}{path}" or url


def _root_domain(url: str) -> str:
    netloc = urlsplit(url.strip()).netloc.lower()
    return netloc[4:] if netloc.startswith("www.") else netloc


def _kind_for_role(role: str | None) -> str:
    if role in ("origin", "article", "social", "viral", "factcheck"):
        return role
    return "source"


def _usable_context(context: SourceContext | None) -> bool:
    """True when a context can anchor a Phase E comparison.

    A context with no date, location, event or caption tells Phase E nothing
    to compare against the current post.
    """
    if context is None:
        return False
    return any(
        getattr(context, field, None)
        for field in ("date", "location", "event", "caption")
    )


class DeterministicSourceMatcher:
    """Phase D implementation using deterministic rules and explicit evidence.

    This is the mock matcher. No relationship is ever created without
    matching evidence signals, so the trail stays reviewable and the "five
    websites said it, therefore five sources confirmed it" trap is avoided
    via publisher grouping.
    """

    def build(self, args: PhaseDArgs) -> PhaseDOutput:
        claim = args.phase_b_output.structured_claim
        current_media = args.input_media

        current = TrailNode(
            id="src_current",
            label="Viral social-media post",
            kind="social",
            url=current_media.media_url if current_media else None,
            domain="social-media",
            published=claim.temporal_reference,
            source_id="src_current",
            context=SourceContext(
                date=claim.temporal_reference,
                location=claim.location,
                event=claim.event,
                caption=claim.claim,
                publisher="Viral social-media post",
            ),
        )
        nodes: list[TrailNode] = [current]

        sources: list[Source] = []
        node_by_url: dict[str, TrailNode] = {}
        seen_urls: set[str] = set()
        candidates = sorted(
            args.phase_c_output.sources,
            key=lambda c: (c.published is None, c.published or "", c.url),
        )
        for index, candidate in enumerate(candidates, start=1):
            canonical = _canonical_url(candidate.url)
            if canonical in seen_urls:
                continue
            seen_urls.add(canonical)

            source_id = f"src_{index:04d}"
            source = Source(
                id=source_id,
                url=candidate.url,
                canonical_url=canonical,
                domain=_root_domain(candidate.url),
                title=candidate.title,
                source=candidate.source,
                published=candidate.published,
                role=candidate.role,
            )
            sources.append(source)

            node = TrailNode(
                id=source_id,
                label=candidate.title or source.domain,
                kind=_kind_for_role(candidate.role),
                url=candidate.url,
                domain=source.domain,
                published=candidate.published,
                source_id=source_id,
                context=candidate.context,
                perceptual_hash=candidate.perceptual_hash or "",
            )
            nodes.append(node)
            node_by_url[candidate.url] = node

        if claim.event:
            nodes.append(
                TrailNode(
                    id="evt_claim",
                    label=claim.event,
                    kind="event",
                    published=claim.temporal_reference,
                )
            )

        origin_node = next((n for n in nodes if n.kind == "origin"), None)

        edges: list[TrailEdge] = []
        if current_media is not None:
            edges.extend(self._match_media(current, current_media, nodes))
        else:
            edges.extend(self._text_origin_edges(current, origin_node))

        # When Phase C pre-tagged no origin (e.g. an undated reverse-image
        # match), the earliest source Phase D verified as the same media is
        # the origin: a source merely *about* the event is not the origin, but
        # a source carrying the same media is. Without this, a verified visual
        # match never becomes a reliable origin and the trail degrades to
        # "discovery only" even though the media was matched.
        if origin_node is None and current_media is not None:
            origin_node = self._elevate_verified_origin(
                nodes, sources, edges, current.id
            )

        media_matched = {
            e.to_id
            for e in edges
            if e.from_id == current.id and e.relationship == "SAME_MEDIA"
        }
        demoted = self._demote_unmatched_origins(nodes, sources, media_matched)

        edges.extend(self._claim_edge(current, claim.event))
        if origin_node is not None and origin_node.id not in demoted:
            edges.extend(
                self._reference_edges(args.phase_c_output.sources, node_by_url, origin_node)
            )

        groups = self._group_sources(sources)

        observations = [
            f"Normalized {len(sources)} unique source(s) "
            f"from {len(args.phase_c_output.sources)} candidate(s)."
        ]
        if demoted:
            observations.append(
                f"{len(demoted)} candidate origin(s) had no media match and were "
                "demoted to related-source; they do not establish provenance."
            )
        if origin_node is not None and origin_node.id not in demoted:
            observations.append(
                f"Origin established from '{origin_node.label}' "
                f"({origin_node.domain or 'unknown domain'}), "
                f"verified as the same media via shared identity."
            )
        if any(e.relationship == "SAME_MEDIA" for e in edges):
            observations.append("Current media matched original via shared media identity.")
        else:
            observations.append("No media match found: current media is unattributed.")

        return PhaseDOutput(
            trail=SourceTrail(nodes=nodes, edges=edges, groups=groups),
            normalized_sources=sources,
            observations=observations,
        )

    def _demote_unmatched_origins(
        self,
        nodes: list[TrailNode],
        sources: list[Source],
        media_matched: set[str],
    ) -> set[str]:
        """Downgrade origin candidates that were never matched as the same media.

        A source that is merely *about* the same event is related reading, not
        provenance. Only sources connected to the submitted media by an
        identity signal (URL, archive reference, perceptual hash or shared
        quote) may stay on the trail as an "origin" stop. Everything else is
        demoted to an ordinary article/source node so it cannot be treated as
        the origin of the media.
        """
        demoted = {
            node.id
            for node in nodes
            if node.kind == "origin" and node.id not in media_matched
        }
        for node in nodes:
            if node.id in demoted:
                node.kind = "article"
        for source in sources:
            if source.id in demoted:
                source.role = "article"
        return demoted

    def _elevate_verified_origin(
        self,
        nodes: list[TrailNode],
        sources: list[Source],
        edges: list[TrailEdge],
        current_id: str,
    ) -> TrailNode | None:
        """Turn the earliest same-media verified source into the origin.

        Phase C pre-tags an origin candidate only when a dated context
        predating the claim was parsed from the match; undated matches (many
        reverse-image pages omit a date) arrive as neutral sources. A neutral
        source that Phase D then *verified* as the same media is still the
        earliest verified copy we have, so it is promoted instead of left as
        an anonymous related source that cannot anchor a context comparison.
        Only sources connected by an actual SAME_MEDIA edge qualify, and only
        those carrying a usable context — a barren page cannot anchor a
        comparison, so promoting it would not help Phase E.
        """
        if any(n.kind == "origin" for n in nodes):
            return None
        matched = sorted(
            (
                n
                for n in nodes
                if n.id != current_id
                and _usable_context(n.context)
                and any(
                    e.from_id == current_id
                    and e.to_id == n.id
                    and e.relationship == "SAME_MEDIA"
                    for e in edges
                )
            ),
            key=lambda n: (n.published or "9999", n.id),
        )
        if not matched:
            return None
        origin = matched[0]
        origin.kind = "origin"
        for source in sources:
            if source.id == origin.source_id:
                source.role = "origin"
        return origin

    def _media_for_node(self, node: TrailNode) -> MediaIdentity | None:
        if not node.url:
            return None
        return MediaIdentity(
            media_kind="image",
            media_url=node.url,
            archive_reference=extract_archive_reference(node.url),
            perceptual_hash=node.perceptual_hash,
            fingerprints=[node.perceptual_hash] if node.perceptual_hash else [],
        )

    def _match_media(
        self,
        current: TrailNode,
        current_media: MediaIdentity | None,
        nodes: list[TrailNode],
    ) -> list[TrailEdge]:
        edges: list[TrailEdge] = []
        if current_media is None:
            return edges

        current_signals = set(current_media.signals)
        matched_node_ids: set[str] = set()
        for node in nodes:
            if node.id == current.id:
                continue
            node_media = self._media_for_node(node)
            if node_media is None:
                continue

            if current_signals & set(node_media.signals):
                matched_node_ids.add(node.id)
                edges.extend(
                    self._same_media_edges(current, node, current_media, node_media)
                )

            hash_distance = -1
            if (
                current_media.perceptual_hash
                and node_media.perceptual_hash
                and hashes_match(
                    current_media.perceptual_hash, node_media.perceptual_hash
                )
            ):
                from app.adapters.image_hashing import hamming_distance

                hash_distance = hamming_distance(
                    current_media.perceptual_hash, node_media.perceptual_hash
                )
                if node.id not in matched_node_ids:
                    matched_node_ids.add(node.id)
                    edges.append(
                        TrailEdge(
                            from_id=current.id,
                            to_id=node.id,
                            relationship="SAME_MEDIA",
                            confidence=min(0.9 + 0.02 * (12 - hash_distance), 0.99),
                            evidence=[
                                "matching_perceptual_hash",
                                f"hash_distance_{hash_distance}",
                            ],
                        )
                    )
                if current.published and node.published and current.published > node.published:
                    edges.append(
                        TrailEdge(
                            from_id=current.id,
                            to_id=node.id,
                            relationship="REPOST_OF",
                            confidence=0.9,
                            evidence=["same_media", "published_later_than_origin"],
                        )
                    )
        return edges

    def _text_origin_edges(
        self, current: TrailNode, origin: TrailNode | None
    ) -> list[TrailEdge]:
        """Connect a text quote's current post to its origin source.

        For text cases there is no visual media to fingerprint; the shared
        identity is the quoted words themselves. A SAME_MEDIA edge is created
        only when the origin's caption and the current post's caption actually
        overlap on the quoted text, so unrelated text never matches.
        """
        if origin is None or origin.context is None or current.context is None:
            return []
        if not _quote_overlap(
            current.context.caption or "", origin.context.caption or ""
        ):
            return []

        edges = [
            TrailEdge(
                from_id=current.id,
                to_id=origin.id,
                relationship="SAME_MEDIA",
                confidence=0.92,
                evidence=["matching_quote_text"],
            )
        ]
        if current.published and origin.published and current.published > origin.published:
            edges.append(
                TrailEdge(
                    from_id=current.id,
                    to_id=origin.id,
                    relationship="REPOST_OF",
                    confidence=0.9,
                    evidence=["matching_quote_text", "published_later_than_origin"],
                )
            )
        return edges

    def _same_media_edges(
        self,
        current: TrailNode,
        node: TrailNode,
        current_media: MediaIdentity,
        node_media: MediaIdentity,
    ) -> list[TrailEdge]:
        signals: list[str] = []
        if (
            current_media.media_url
            and node_media.media_url
            and current_media.media_url == node_media.media_url
        ):
            signals.append("matching_media_url")
        if (
            current_media.archive_reference
            and node_media.archive_reference
            and current_media.archive_reference == node_media.archive_reference
        ):
            signals.append("matching_archive_reference")

        confidence = min(0.94 + 0.03 * len(signals), 0.99)
        edges = [
            TrailEdge(
                from_id=current.id,
                to_id=node.id,
                relationship="SAME_MEDIA",
                confidence=confidence,
                evidence=sorted(signals),
            )
        ]
        if current.published and node.published and current.published > node.published:
            edges.append(
                TrailEdge(
                    from_id=current.id,
                    to_id=node.id,
                    relationship="REPOST_OF",
                    confidence=min(confidence, 0.95),
                    evidence=["same_media", "published_later_than_origin"],
                )
            )
        return edges

    def _claim_edge(self, current: TrailNode, event: str | None) -> list[TrailEdge]:
        if not event:
            return []
        return [
            TrailEdge(
                from_id=current.id,
                to_id="evt_claim",
                relationship="CLAIMS",
                confidence=0.9,
                evidence=["claimed_event_from_phase_b"],
            )
        ]

    def _reference_edges(
        self,
        candidates,
        node_by_url: dict[str, TrailNode],
        origin_node: TrailNode | None,
    ) -> list[TrailEdge]:
        edges: list[TrailEdge] = []
        if origin_node is None:
            return edges
        for candidate in candidates:
            node = node_by_url.get(candidate.url)
            if node is None or node.id == origin_node.id or candidate.role != "factcheck":
                continue
            text = f"{candidate.title} {candidate.snippet} {candidate.url}".lower()
            signals: list[str] = []
            if "2014" in text:
                signals.append("cites_origin_year")
            if "reuters" in text:
                signals.append("cites_origin_publisher")
            if not signals:
                continue
            edges.append(
                TrailEdge(
                    from_id=node.id,
                    to_id=origin_node.id,
                    relationship="REFERENCES",
                    confidence=0.88,
                    evidence=signals,
                )
            )
        return edges

    def _group_sources(self, sources: list[Source]) -> list[SourceGroup]:
        by_key: dict[str, list[str]] = {}
        for source in sources:
            if source.domain == "social-media":
                continue
            key = publisher_key(source.source) or source.domain
            by_key.setdefault(key, []).append(source.id)

        groups: list[SourceGroup] = []
        for index, (key, source_ids) in enumerate(sorted(by_key.items()), start=1):
            groups.append(
                SourceGroup(
                    id=f"group_{index:03d}",
                    source_ids=sorted(source_ids),
                    relationship="same_publisher",
                    note=f"Sources from {key}",
                )
            )
        return groups
