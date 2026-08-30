"""Tests for the evidence cache and the parallel discovery path.

These exercise the performance layer without any network: fake providers
record calls, and the assertions focus on cache semantics (hit/miss/TTL),
`cached` provenance, and the fact that text + image discovery run
concurrently without changing the merged output.
"""

from app.domain.image_search import ImageSearchResult, MediaSearchResponse
from app.domain.search import SearchResponse, SearchResult
from app.engine.real_run import run_investigation
from app.services.evidence_cache import (
    CachingImageSearchProvider,
    CachingSearchProvider,
    EvidenceCache,
)
from app.services.input_service import RawInput


class FakeSearch:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def search(self, query: str, *, max_results: int = 5) -> SearchResponse:
        self.calls.append(query)
        return SearchResponse(
            query=query,
            results=[
                SearchResult(
                    title=f"hit for {query}",
                    url=f"https://example.com/{len(self.calls)}",
                    provider="fake",
                )
            ],
        )


class FakeImageSearch:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def search_image(
        self, media_url: str, *, max_results: int = 10
    ) -> MediaSearchResponse:
        self.calls.append(media_url)
        return MediaSearchResponse(
            media_url=media_url,
            results=[
                ImageSearchResult(
                    title="visual match",
                    url="https://example.com/img/1",
                    provider="fake",
                )
            ],
        )

    def search_image_bytes(
        self,
        data: bytes,
        *,
        filename: str = "upload.jpg",
        content_type: str = "image/jpeg",
        max_results: int = 10,
    ) -> MediaSearchResponse:
        self.calls.append(filename)
        return MediaSearchResponse(
            media_url=filename,
            results=[
                ImageSearchResult(
                    title="visual match",
                    url="https://example.com/img/1",
                    provider="fake",
                )
            ],
        )


# --- Cache semantics --------------------------------------------------------


def test_text_search_hit_is_replayed_with_provenance():
    cache = EvidenceCache(path=None)
    inner = FakeSearch()
    provider = CachingSearchProvider(inner, cache)

    first = provider.search("Oso mudslide 2014")
    second = provider.search("Oso mudslide 2014")

    assert len(inner.calls) == 1
    assert len(first.results) == len(second.results)
    assert first.results[0].cached is False
    assert second.results[0].cached is True
    assert any("evidence cache" in n for n in second.notes)
    assert not any("evidence cache" in n for n in first.notes)


def test_normalized_query_aliases_hit_same_entry():
    cache = EvidenceCache(path=None)
    inner = FakeSearch()
    provider = CachingSearchProvider(inner, cache)

    provider.search("  Oso   mudslide  ")
    second = provider.search("oso mudslide")

    assert len(inner.calls) == 1
    assert second.results[0].cached is True


def test_cache_respects_ttl():
    cache = EvidenceCache(path=None, ttl_seconds=0)
    inner = FakeSearch()
    provider = CachingSearchProvider(inner, cache)

    provider.search("same query")
    provider.search("same query")

    assert len(inner.calls) == 2


def test_image_cache_is_keyed_by_bytes():
    cache = EvidenceCache(path=None)
    inner = FakeImageSearch()
    provider = CachingImageSearchProvider(inner, cache)

    provider.search_image_bytes(b"aaa")
    provider.search_image_bytes(b"aaa")
    provider.search_image_bytes(b"bbb")

    assert len(inner.calls) == 2


def test_image_cache_marks_hits():
    cache = EvidenceCache(path=None)
    inner = FakeImageSearch()
    provider = CachingImageSearchProvider(inner, cache)

    first = provider.search_image("https://img.example.com/a.jpg")
    second = provider.search_image("https://img.example.com/a.jpg")

    assert len(inner.calls) == 1
    assert first.results[0].cached is False
    assert second.results[0].cached is True


def test_empty_image_results_are_never_cached():
    class EmptyImageSearch:
        def __init__(self) -> None:
            self.calls = 0

        def search_image(self, media_url: str, *, max_results: int = 10):
            self.calls += 1
            return MediaSearchResponse(
                media_url=media_url, status="SEARCH_RESULTS_EMPTY"
            )

        def search_image_bytes(
            self,
            data: bytes,
            *,
            filename: str = "upload.jpg",
            content_type: str = "image/jpeg",
            max_results: int = 10,
        ):
            self.calls += 1
            return MediaSearchResponse(
                media_url=filename, status="SEARCH_RESULTS_EMPTY"
            )

    cache = EvidenceCache(path=None)
    inner = EmptyImageSearch()
    provider = CachingImageSearchProvider(inner, cache)

    provider.search_image_bytes(b"same")
    provider.search_image_bytes(b"same")

    # A zero-result outcome (landing shell, rate limit, empty result set) must
    # not be persisted, or it would mask a later working run for the TTL.
    assert inner.calls == 2


def test_empty_text_results_are_never_cached():
    class EmptySearch:
        def __init__(self) -> None:
            self.calls = 0

        def search(self, query: str, *, max_results: int = 5) -> SearchResponse:
            self.calls += 1
            return SearchResponse(query=query, results=[], notes=["rate limited"])

        def close(self) -> None:
            pass

    cache = EvidenceCache(path=None)
    inner = EmptySearch()
    provider = CachingSearchProvider(inner, cache)

    provider.search("nothing found")
    provider.search("nothing found")

    assert inner.calls == 2


def test_cache_close_delegates_to_inner():
    class Closable(FakeSearch):
        def __init__(self) -> None:
            super().__init__()
            self.closed = False

        def close(self) -> None:
            self.closed = True

    inner = Closable()
    provider = CachingSearchProvider(inner, EvidenceCache(path=None))
    provider.close()
    assert inner.closed is True


def test_cache_file_is_round_trippable(tmp_path):
    cache = EvidenceCache(path=str(tmp_path / "cache.json"))
    inner = FakeSearch()
    provider = CachingSearchProvider(inner, cache)
    provider.search("persisted query")

    reloaded = EvidenceCache(path=str(tmp_path / "cache.json"))
    replayed = CachingSearchProvider(FakeSearch(), reloaded).search(
        "persisted query"
    )
    assert replayed.results[0].cached is True


# --- Parallel discovery -----------------------------------------------------


def _image_raw() -> RawInput:
    return RawInput(
        type="image",
        content="https://img.example.com/oso.jpg",
        visual_reference="https://img.example.com/oso.jpg",
        extracted_text="This photo shows the rescue dog after the Oso mudslide.",
    )


def test_parallel_run_calls_both_providers_once():
    search = FakeSearch()
    image = FakeImageSearch()
    run = run_investigation(
        _image_raw(), search=search, image_search=image, parallel=True
    )
    assert search.calls
    assert len(image.calls) == 1
    assert run.phase_c.sources
    assert run.image_matches


def test_parallel_and_sequential_produce_same_merged_sources():
    run_par = run_investigation(
        _image_raw(),
        search=FakeSearch(),
        image_search=FakeImageSearch(),
        parallel=True,
    )
    run_seq = run_investigation(
        _image_raw(),
        search=FakeSearch(),
        image_search=FakeImageSearch(),
        parallel=False,
    )
    assert [s.url for s in run_par.phase_c.sources] == [
        s.url for s in run_seq.phase_c.sources
    ]
    assert run_par.notes == run_seq.notes


def test_parallel_without_image_provider_is_sequential():
    search = FakeSearch()
    run = run_investigation(
        _image_raw(), search=search, image_search=None, parallel=True
    )
    assert search.calls
    assert not run.image_matches
