"""Phase C source-discovery tests.

The rule-based extractor marks a media upload with no readable text (no
caption, no OCR, no vision output) as non-searchable: Phase C must never turn
the internal upload URL or placeholder phrase into a web query, otherwise the
trail fills with unrelated pages about image hosting.
"""

from app.domain.claim import StructuredClaim
from app.domain.phase_b import PhaseBOutput
from app.domain.phase_c_args import PhaseCArgs
from app.domain.search import SearchResponse, SearchResult
from app.steps.phase_c import SourceDiscoveryStep


def _args(claim: StructuredClaim) -> PhaseCArgs:
    return PhaseCArgs(
        phase_b_output=PhaseBOutput(
            structured_claim=claim, claims=[claim.claim]
        )
    )


class _ForbiddenSearch:
    def search(self, query: str, *, max_results: int = 5) -> SearchResponse:
        raise AssertionError(f"text search must not run for this input, got: {query}")


class _FakeSearch:
    def __init__(self, url: str = "https://abcnews.com/article/x") -> None:
        self._url = url
        self.seen: list[str] = []

    def search(self, query: str, *, max_results: int = 5) -> SearchResponse:
        self.seen.append(query)
        return SearchResponse(
            query=query,
            results=[
                SearchResult(title="A result", url=self._url, snippet="s")
            ],
        )


def test_non_searchable_claim_runs_no_text_search_and_explains():
    claim = StructuredClaim(
        claim="A submitted image with no readable text or caption",
        entities=[],
        claim_type="unclear",
        searchable=False,
    )
    step = SourceDiscoveryStep(search_provider=_ForbiddenSearch())
    out = step.discover(_args(claim))
    assert out.queries == []
    assert out.sources == []
    assert out.coverage == "none"
    assert any("reverse-image" in note for note in out.notes)


def test_searchable_claim_still_searches_its_text():
    claim = StructuredClaim(
        claim="Oso mudslide rescue dog",
        entities=["Oso"],
        claim_type="event_attribution",
        searchable=True,
    )
    provider = _FakeSearch()
    step = SourceDiscoveryStep(search_provider=provider)
    out = step.discover(_args(claim))
    assert "Oso mudslide rescue dog" in out.queries
    assert out.sources[0].url == "https://abcnews.com/article/x"
    assert provider.seen == ["Oso mudslide rescue dog"]


class _CrashingSearch:
    def search(self, query: str, *, max_results: int = 5) -> SearchResponse:
        raise RuntimeError("provider exploded")


def test_provider_crash_never_takes_down_discovery():
    claim = StructuredClaim(
        claim="Some claim to search for",
        entities=[],
        claim_type="event_attribution",
        searchable=True,
    )
    step = SourceDiscoveryStep(search_provider=_CrashingSearch())
    out = step.discover(_args(claim))
    assert out.sources == []
    assert out.coverage == "none"
    assert any("RuntimeError" in note for note in out.notes)
