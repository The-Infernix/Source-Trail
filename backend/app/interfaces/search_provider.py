from typing import Protocol

from app.domain.search import SearchResponse


class SearchProvider(Protocol):
    def search(self, query: str, *, max_results: int = 5) -> SearchResponse: ...
