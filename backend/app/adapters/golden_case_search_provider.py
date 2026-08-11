from app.domain.context import SourceContext
from app.domain.search import SearchResponse, SearchResult
from app.interfaces.search_provider import SearchProvider
from app.schemas.golden_case import GoldenCase


class GoldenCaseSearchProvider(SearchProvider):
    """Mock reverse-image/event search used only for golden-case testing.

    Returns the fixture-grounded candidates for a case: the original archive
    entry, coverage of the original event (the article URL is synthesized for
    the mock from the archive reference slug), and the fact-check articles
    listed in the case's evidence. Text/quote cases (no media URL) emit a
    role="origin" result grounded in the quote's evidence so the trail has an
    origin node for same-media (quote) matching.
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
            origin_title = "Reuters Pictures archive — Oso mudslide rescue dog 'Tryon'"
            article_url = (
                f"{inp.media_url.rsplit('/', 1)[0]}/USA-MUDSLIDE-WASHINGTONSTATE.html"
            )
            results.append(
                SearchResult(
                    title="Oso, Washington mudslide news coverage",
                    url=article_url,
                    snippet=original.context,
                    source="Reuters Pictures",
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
