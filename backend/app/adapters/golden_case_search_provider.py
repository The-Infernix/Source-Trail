import re

from app.domain.context import SourceContext
from app.domain.search import SearchResponse, SearchResult
from app.interfaces.search_provider import SearchProvider
from app.schemas.golden_case import GoldenCase


class GoldenCaseSearchProvider(SearchProvider):
    """Mock reverse-image/event search used only for golden-case testing.

    Returns the fixture-grounded candidates for a case: the original archive
    entry, coverage of the original event (the article URL is synthesized for
    the mock from the case id), and the fact-check articles listed in the
    case's evidence. Text/quote cases (no media URL) emit a role="origin"
    result grounded in the quote's evidence so the trail has an origin node
    for same-media (quote) matching.

    Everything emitted is grounded in the fixture's own `expected.original`
    block; no case-specific text is hard-coded here.
    """

    def __init__(self, case: GoldenCase) -> None:
        self._case = case

    def search(self, query: str, *, max_results: int = 5) -> SearchResponse:
        results: list[SearchResult] = []
        case = self._case
        inp = case.input
        original = case.expected.original

        origin_context = SourceContext(
            date=original.date,
            location=original.location,
            event=original.event,
            caption=original.caption,
            publisher=original.source,
            photographer=original.photographer,
        )

        if inp.media_url:
            origin_url = inp.media_url
            origin_title = self._media_origin_title(case)
            article_url = self._coverage_url(case)
            results.append(
                SearchResult(
                    title=f"{self._short(original.event)} news coverage",
                    url=article_url,
                    snippet=original.context,
                    source=self._short(original.source),
                    published=original.date,
                    role="article",
                    context=origin_context,
                )
            )
        else:
            origin_url = self._text_origin_url(case)
            origin_title = original.source

        results.append(
            SearchResult(
                title=origin_title,
                url=origin_url,
                snippet=original.caption,
                source=original.source,
                published=original.date,
                role="origin",
                context=origin_context,
            )
        )

        for item in case.evidence:
            results.append(
                SearchResult(
                    title=f"{item.source} fact check",
                    url=item.url,
                    snippet=item.supports,
                    source=item.source,
                    published=item.date,
                    role="factcheck",
                )
            )

        return SearchResponse(query=query, results=results[:max_results])

    @staticmethod
    def _short(text: str | None, limit: int = 60) -> str:
        """Condense a long fixture field to a label: drop clauses, cap length."""
        text = (text or "").split(";")[0].split(":")[0].strip()
        if len(text) <= limit:
            return text
        return text[: limit - 1].rstrip() + "…"

    def _media_origin_title(self, case: GoldenCase) -> str:
        """A concise, case-grounded label for the original media node."""
        event = self._short(case.expected.original.event, limit=50)
        if event:
            return f"Original {case.input.media_type} — {event}"
        return f"Original {case.input.media_type}"

    def _coverage_url(self, case: GoldenCase) -> str:
        """Synthesize the original-event coverage URL from the case id."""
        slug = re.sub(r"[^a-z0-9]+", "-", case.id.lower())
        return f"{case.input.media_url.rsplit('/', 1)[0]}/{slug}-coverage.html"

    @staticmethod
    def _text_origin_url(case) -> str:
        """Pick the quote's origin URL for a text case from the evidence list.

        Prefers an explicitly-flagged origin transcript, then a primary-source
        host (interview/repost/transcript), then any primary evidence. The URL
        only anchors the origin node; its context carries the ground truth.
        """
        primary_hosts = (
            "youtube.com", "facebook.com", "jfklibrary.org", "archives.gov",
            "ushistory.org", "shapell.org", "twitter.com", "x.com",
            "gettyimages.com",
        )
        for item in case.evidence:
            if item.type == "primary" and "origin" in item.supports.lower():
                return item.url
        for item in case.evidence:
            if item.url and any(host in item.url for host in primary_hosts):
                return item.url
        for item in case.evidence:
            if item.type == "primary":
                return item.url
        return case.evidence[0].url if case.evidence else "https://example.com/origin"
