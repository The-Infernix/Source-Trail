from pydantic import BaseModel

from app.domain.context import SourceContext
from app.domain.image_search import ImageSearchResult
from app.domain.search import SearchResult


def publisher_key(source_name: str | None) -> str:
    """Normalize a publisher name to a group key.

    "Reuters Fact Check" and "Reuters Pictures" both group as "reuters" so a
    fact-check from the origin's own publisher is never counted as an
    independent confirmation.
    """
    if not source_name:
        return ""
    value = source_name.strip().lower()
    for suffix in (" fact check", " fact-check", " factcheck", " pictures", " news"):
        if value.endswith(suffix):
            value = value[: -len(suffix)]
            break
    return value.strip()


class CandidateSource(BaseModel):
    """A raw, unverified candidate surfaced by source discovery (Phase C).

    Deliberately separate from trail nodes: a candidate only joins the trail
    once Phase D has matched it and assigned relationships with evidence.
    """

    url: str
    title: str = ""
    snippet: str = ""
    source: str | None = None
    published: str | None = None
    role: str | None = None
    context: SourceContext | None = None
    provider: str = ""
    retrieved_at: str = ""
    perceptual_hash: str = ""
    cached: bool = False

    @classmethod
    def from_search_result(cls, result: SearchResult) -> "CandidateSource":
        return cls(
            url=result.url,
            title=result.title,
            snippet=result.snippet,
            source=result.source,
            published=result.published,
            role=result.role,
            context=result.context,
            provider=result.provider,
            retrieved_at=result.retrieved_at,
            cached=result.cached,
        )

    @classmethod
    def from_image_search_result(
        cls, result: ImageSearchResult, *, role: str | None = None
    ) -> "CandidateSource":
        snippet = (
            f"visual match (similarity {result.similarity:.2f})"
            if result.similarity is not None
            else "visual match"
        )
        return cls(
            url=result.url,
            title=result.title or result.image_url,
            snippet=snippet,
            source=result.provider,
            role=role,
            context=result.context,
            provider=result.provider,
            retrieved_at=result.retrieved_at,
            perceptual_hash=result.perceptual_hash,
            cached=result.cached,
        )


class Source(BaseModel):
    """A normalized, deduplicated source with a stable internal id.

    URLs are never the identity; every source carries a stable `id`, a
    canonical URL and its root domain.
    """

    id: str
    url: str
    canonical_url: str
    domain: str
    title: str = ""
    source: str | None = None
    published: str | None = None
    role: str | None = None


class SourceGroup(BaseModel):
    """A set of sources treated as a single origin (e.g. same publisher).

    Later phases reason about independent corroboration across groups, so a
    syndicated repost is never counted as an independent confirmation.
    """

    id: str
    source_ids: list[str] = []
    relationship: str = "same_publisher"
    note: str | None = None
