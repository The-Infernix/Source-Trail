from pydantic import BaseModel

from app.domain.context import SourceContext

# Machine-readable reverse-image-search outcomes shared by providers and the
# evidence cache. These let callers distinguish a failed request, a JS-only
# landing page, an empty result set, and a parse failure instead of collapsing
# every case into "no matches".
STATUS_REQUEST_FAILED = "SEARCH_REQUEST_FAILED"
STATUS_LANDING_PAGE = "SEARCH_LANDING_PAGE"
STATUS_RESULTS_PARSED = "SEARCH_RESULTS_PARSED"
STATUS_RESULTS_EMPTY = "SEARCH_RESULTS_EMPTY"
STATUS_PARSER_FAILED = "PARSER_FAILED"


class ImageSearchResult(BaseModel):
    """A reverse-image-search match with explicit provenance.

    `url` is the page that contains the matched image; `image_url` is the
    matched image file itself. `similarity` is a 0..1 visual closeness score
    when one could be computed (a provider-reported value when available,
    otherwise derived from the perceptual-hash distance between the query
    image and the matched image). `perceptual_hash` lets the media matcher
    independently compare the match against the query image. `context`
    carries whatever structured context the provider could derive from the
    matched page (e.g. date, event, publisher) so later phases can compare
    it against the current claim.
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
    cached: bool = False


class MediaSearchResponse(BaseModel):
    """Reverse-image search outcome for one media reference.

    `notes` record what happened (matches found, backend unreachable, rate
    limited, ...) so a run stays auditable even when no matches come back.
    `query_hash` is the perceptual hash of the queried media when the
    provider could compute it.

    `status` is a machine-readable outcome code so callers can distinguish a
    failed request, a JavaScript-only landing page, an empty result set, and
    a parse failure from one another instead of treating every case as
    "no matches". The `*_count` fields are the pipeline's own observations:
    how many raw candidates Yandex listed, how many survived parsing, how
    many candidate images were downloaded and hashed, and how many of those
    are perceptual matches of the query image. These are diagnostics, not
    evidence: an empty result set means the parser saw no candidates, which
    is different from Yandex having found no copies.
    """

    media_url: str
    results: list[ImageSearchResult] = []
    notes: list[str] = []
    query_hash: str = ""
    status: str = ""
    raw_candidate_count: int = 0
    parsed_candidate_count: int = 0
    downloaded_candidate_count: int = 0
    same_media_candidate_count: int = 0
