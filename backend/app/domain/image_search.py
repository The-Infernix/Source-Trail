from pydantic import BaseModel

from app.domain.context import SourceContext


class ImageSearchResult(BaseModel):
    """A reverse-image-search match with explicit provenance.

    `url` is the page that contains the matched image; `image_url` is the
    matched image file itself. `similarity` is the provider's reported
    visual closeness (0..1) when available, and `perceptual_hash` lets the
    media matcher independently compare the match against the query image.
    `context` carries whatever structured context the provider could derive
    from the matched page (e.g. date, event, publisher) so later phases can
    compare it against the current claim.
    """

    title: str = ""
    url: str
    image_url: str = ""
    match_type: str = "visual"
    similarity: float | None = None
    provider: str = ""
    retrieved_at: str = ""
    perceptual_hash: str = ""
    context: SourceContext | None = None


class MediaSearchResponse(BaseModel):
    """Reverse-image search outcome for one media reference.

    `notes` record what happened (matches found, backend unreachable, rate
    limited, ...) so a run stays auditable even when no matches come back.
    `query_hash` is the perceptual hash of the queried media when the
    provider could compute it.
    """

    media_url: str
    results: list[ImageSearchResult] = []
    notes: list[str] = []
    query_hash: str = ""
