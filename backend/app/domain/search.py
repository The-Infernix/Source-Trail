from pydantic import BaseModel

from app.domain.context import SourceContext


class SearchResult(BaseModel):
    """A single web result with explicit provenance.

    `provider` names the search backend (e.g. "golden_case", "real_search")
    and `retrieved_at` records when the result was actually retrieved, so a
    real-world investigation stays auditable.
    """

    title: str
    url: str
    snippet: str = ""
    source: str | None = None
    published: str | None = None
    role: str | None = None
    context: SourceContext | None = None
    provider: str = ""
    backend: str = ""
    retrieved_at: str = ""
    cached: bool = False


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult] = []
    notes: list[str] = []
