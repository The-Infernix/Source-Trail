from app.domain.search import SearchResponse
from app.interfaces.search_provider import SearchProvider


class StubSearchProvider(SearchProvider):
    """Returns no results yet — real search integration (e.g., DuckDuckGo) is pending."""

    def search(self, query: str, *, max_results: int = 5) -> SearchResponse:
        return SearchResponse(query=query, results=[])
