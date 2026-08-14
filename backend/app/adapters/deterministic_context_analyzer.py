import re

from app.domain.phase_d import TrailNode
from app.domain.phase_e import ContextComparison, ContextPair, PhaseEOutput
from app.domain.phase_e_args import PhaseEArgs
from app.services.claim_extractor import PERSONS

_STOPWORDS = {
    "the", "to", "of", "and", "in", "on", "for", "with", "a", "an", "is",
    "are", "was", "were", "at", "by", "this", "that", "from", "or", "as",
    "be", "it", "its", "i", "we", "you", "he", "she", "they", "have", "has",
    "had", "do", "does", "did", "not", "but", "so", "if", "there", "their",
}

# A content reframed from "hypothetical / joke / mock" framing into a literal
# assertion is a meaning change even when the quoted words are identical.
_HYPOTHETICAL_MARKERS = (
    "hypothetical",
    "imagine",
    "what if",
    "mocking",
    "mock",
    "rhetorical",
    "joke",
)


def _normalize(value: str | None) -> str:
    return " ".join(re.findall(r"[a-z0-9']+", (value or "").lower()))


def _tokens(value: str | None) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9']+", (value or "").lower()) if t not in _STOPWORDS}


def _same_time(a: str, b: str) -> bool | None:
    """True when two date strings fall in the same year, False when their years
    differ, None when no year can be parsed from either side.

    "2007" and "2007-12" are the same context (precision difference), while
    "2014-03-30" and "2023-02-06" are different years and a real change.
    """
    years: set[str] = set()
    for value in (a, b):
        match = re.search(r"\b(?:19|20)\d{2}\b", value)
        if match:
            years.add(match.group(0))
    if not years:
        return None
    return len(years) == 1


class DeterministicContextAnalyzer:
    """Phase E implementation comparing structured node contexts.

    Detects and explains contextual differences. Deliberately no verdict:
    "same image, different context" is reported, not judged.

    v0.2 adds the ``narrative_context`` dimension: an observable comparison of
    whether the *story* the content is presented as changed between contexts.
    It is derived deterministically from the event/location/caption metadata
    and, for quotes, from the attributed speaker — it never declares that
    "meaning changed" on its own, it reports the observable difference.
    """

    DIMENSIONS = (
        "date",
        "location",
        "event",
        "caption",
        "attribution",
        "photographer",
        "narrative_context",
    )

    def analyze(self, args: PhaseEArgs) -> PhaseEOutput:
        trail = args.phase_d_output.trail
        claim = args.phase_b_output.structured_claim
        original_node = self._reliable_origin(trail)
        current_node = next(
            (n for n in trail.nodes if n.kind in ("social", "viral") and n.context),
            None,
        )

        if original_node is None or current_node is None:
            return self._cannot_compare(original_node, current_node)

        original = original_node.context
        current = current_node.context

        comparisons = [
            comparison
            for comparison in [
                self._compare("date", original.date, current.date),
                self._compare("location", original.location, current.location),
                self._compare("event", original.event, current.event),
                self._compare("caption", original.caption, current.caption),
                self._compare("attribution", original.publisher, current.publisher),
                self._compare(
                    "photographer", original.photographer, current.photographer
                ),
                self._compare_narrative(claim.claim_type, original, current),
            ]
            if comparison is not None
        ]
        comparisons = self._apply_narrative_consistency(comparisons)
        changed = [c for c in comparisons if c.change_type != "same"]

        notes = [f"Compared {len(comparisons)} dimension(s); {len(changed)} changed."]
        if any(
            c.detail == "wording/precision difference; narrative unchanged"
            for c in comparisons
        ):
            notes.append(
                "Narrative is consistent across contexts; lexical differences in "
                "the retelling are not treated as contextual changes."
            )

        return PhaseEOutput(
            original=self._pair(original_node.label, original),
            current=self._pair(current_node.label, current),
            comparisons=comparisons,
            origin_found=True,
            notes=notes,
        )

    @classmethod
    def _apply_narrative_consistency(cls, comparisons: list[ContextComparison]):
        """Demote lexical differences when the narrative itself did not change.

        A caption/location/etc. that differs only in wording while the story
        (event + caption + attribution) stays the same is not a contextual
        change. Dates are excluded: a genuinely different date is still a change
        even when the surrounding narrative matches.
        """
        narrative = next(
            (c for c in comparisons if c.dimension == "narrative_context"), None
        )
        if narrative is None or narrative.change_type != "same":
            return comparisons
        return [
            (
                c.model_copy(
                    update={
                        "change_type": "same",
                        "detail": "wording/precision difference; narrative unchanged",
                    }
                )
                if c.dimension not in ("narrative_context", "date")
                and c.change_type != "same"
                else c
            )
            for c in comparisons
        ]

    @staticmethod
    def _reliable_origin(trail) -> TrailNode | None:
        """The origin node the submitted media was verified against.

        An origin is only reliable when the submitted media is connected to it
        by a SAME_MEDIA edge (shared URL/archive reference, perceptual hash, or
        quoted text). A source that is merely about the same subject — even an
        old one — is not the origin of the media.
        """
        current = next(
            (n for n in trail.nodes if n.kind in ("social", "viral")), None
        )
        if current is None:
            return None
        same_media_to = {
            e.to_id
            for e in trail.edges
            if e.from_id == current.id and e.relationship == "SAME_MEDIA"
        }
        return next(
            (
                n
                for n in trail.nodes
                if n.kind == "origin" and n.id in same_media_to and n.context
            ),
            None,
        )

    @staticmethod
    def _cannot_compare(original_node, current_node) -> PhaseEOutput:
        if original_node is None and current_node is None:
            note = "no reliable original and no current context; cannot compare"
        elif original_node is None:
            note = (
                "no reliable origin found: no discovered source could be verified "
                "as the same media, so context was not compared; related sources "
                "do not establish provenance"
            )
        else:
            note = "current node missing context; cannot compare"
        return PhaseEOutput(
            original=(
                ContextPair()
                if original_node is None
                else DeterministicContextAnalyzer._pair(
                    original_node.label, original_node.context
                )
            ),
            current=(
                ContextPair()
                if current_node is None
                else DeterministicContextAnalyzer._pair(
                    current_node.label, current_node.context
                )
            ),
            comparisons=[],
            origin_found=original_node is not None and current_node is not None,
            notes=[note],
        )

    @staticmethod
    def _pair(label: str, ctx) -> ContextPair:
        return ContextPair(
            label=label,
            date=ctx.date,
            location=ctx.location,
            event=ctx.event,
            caption=ctx.caption,
            publisher=ctx.publisher,
            photographer=ctx.photographer,
        )

    @staticmethod
    def _compare(dimension: str, original: str | None, current: str | None):
        if not original and not current:
            return None
        if not original:
            return ContextComparison(
                dimension=dimension,
                original=None,
                current=current,
                change_type="added",
                detail=f"{dimension} present only in the current context",
            )
        if not current:
            return ContextComparison(
                dimension=dimension,
                original=original,
                current=None,
                change_type="missing",
                detail=f"{dimension} dropped from the current context",
            )
        if original == current:
            return ContextComparison(
                dimension=dimension,
                original=original,
                current=current,
                change_type="same",
                detail="unchanged",
            )
        if dimension == "date":
            same_time = _same_time(original, current)
            if same_time is not None:
                return ContextComparison(
                    dimension=dimension,
                    original=original,
                    current=current,
                    change_type="same" if same_time else "mismatch",
                    detail="same time frame" if same_time else f"{dimension} changed",
                )
        if dimension == "caption":
            return ContextComparison(
                dimension=dimension,
                original=original,
                current=current,
                change_type="reframing",
                detail="caption/narrative rewritten",
            )
        return ContextComparison(
            dimension=dimension,
            original=original,
            current=current,
            change_type="mismatch",
            detail=f"{dimension} changed",
        )

    # --- narrative_context -------------------------------------------------

    @classmethod
    def _compare_narrative(cls, claim_type: str, original, current):
        original_narrative = cls._narrative_of(original)
        current_narrative = cls._narrative_of(current)
        if not original_narrative and not current_narrative:
            return None
        if not original_narrative:
            return ContextComparison(
                dimension="narrative_context",
                original=None,
                current=current_narrative,
                change_type="added",
                detail="narrative present only in the current context",
            )
        if not current_narrative:
            return ContextComparison(
                dimension="narrative_context",
                original=original_narrative,
                current=None,
                change_type="missing",
                detail="narrative dropped from the current context",
            )

        if claim_type == "quote_attribution":
            changed = cls._quote_narrative_changed(original, current)
        else:
            changed = not cls._narrative_consistent(original, current)

        return ContextComparison(
            dimension="narrative_context",
            original=original_narrative,
            current=current_narrative,
            change_type="reframing" if changed else "same",
            detail=(
                "content reframed between original and current contexts"
                if changed
                else "narrative consistent across contexts"
            ),
        )

    @staticmethod
    def _narrative_of(ctx) -> str | None:
        parts = [part for part in (ctx.event, ctx.caption) if part]
        if not parts:
            return None
        return " — ".join(parts)[:240]

    @classmethod
    def _narrative_consistent(cls, original, current) -> bool:
        """True when both contexts tell the same observable story.

        Event and location must agree (substring containment, normalized) and
        the captions must overlap meaningfully. Location only votes when both
        sides carry one; a story agrees when most signals agree.
        """
        votes = [cls._contains_any(original.event, current.event)]
        if original.location and current.location:
            votes.append(cls._contains_any(original.location, current.location))
        votes.append(cls._caption_consistent(original.caption, current.caption))
        return votes.count(True) >= 2

    @staticmethod
    def _contains_any(a: str | None, b: str | None) -> bool:
        na, nb = _normalize(a), _normalize(b)
        if not na or not nb:
            return False
        return na in nb or nb in na

    @classmethod
    def _caption_consistent(cls, a: str | None, b: str | None) -> bool:
        ta, tb = _tokens(a), _tokens(b)
        if not ta or not tb:
            return False
        return len(ta & tb) / len(ta | tb) >= 0.25

    @classmethod
    def _quote_narrative_changed(cls, original, current) -> bool:
        """Attribution drift: the words stay but the speaker changes.

        Also catches a hypothetical/joke reframed into a literal assertion.
        """
        original_speakers = cls._speakers_of(original)
        current_speakers = cls._speakers_of(current)
        if original_speakers and current_speakers:
            attribution_changed = not (set(original_speakers) & set(current_speakers))
        elif original_speakers or current_speakers:
            attribution_changed = True
        else:
            attribution_changed = not cls._caption_consistent(
                original.caption, current.caption
            )

        framing_changed = cls._has_hypothetical_framing(original) and not (
            cls._has_hypothetical_framing(current)
        )
        return attribution_changed or framing_changed

    @staticmethod
    def _speakers_of(ctx) -> list[str]:
        text = " ".join(filter(None, [ctx.caption, ctx.publisher])).lower()
        return [
            name
            for name, aliases in PERSONS.items()
            if any(re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", text) for alias in aliases)
        ]

    @staticmethod
    def _has_hypothetical_framing(ctx) -> bool:
        return any(marker in (ctx.caption or "").lower() for marker in _HYPOTHETICAL_MARKERS)
