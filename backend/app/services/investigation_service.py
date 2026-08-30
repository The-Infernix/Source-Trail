import re
from pathlib import Path

from app.adapters.real_image_search_provider import RealImageSearchProvider
from app.adapters.real_search_provider import RealSearchProvider
from app.adapters.url_fetcher import UrlFetchError, fetch_url
from app.config import BASE_DIR, settings, uploads_dir
from app.engine.real_run import run_investigation
from app.schemas.investigation import Investigation, InvestigationRequest
from app.services.evidence_cache import (
    CachingImageSearchProvider,
    CachingSearchProvider,
    EvidenceCache,
)
from app.services.input_service import RawInput
from app.services.investigation_mapper import map_run_to_investigation

_CACHE = EvidenceCache(
    path=(
        Path(settings.evidence_cache_path)
        if settings.evidence_cache_path
        else BASE_DIR / ".cache" / "evidence_cache.json"
    ),
    ttl_seconds=settings.evidence_cache_ttl_seconds,
)


def create_investigation(request: InvestigationRequest) -> Investigation:
    """Run a real A -> F investigation for the given input.

    Always runs the live pipeline (input -> claim extraction -> source
    discovery -> source trail -> context analysis -> verification ->
    guidance) against real web providers, then maps the phase outputs into
    the frontend contract. The result carries `assessment="NO_VERDICT"` —
    the engine organizes evidence, it does not judge.

    There is no bundled demo and no mock mode: every `/api/investigations`
    request is a real run, so fixture content can never stand in for it.
    """
    raw = RawInput(
        type=request.input_type,
        content=request.content,
        extracted_text=_extract_text_for_request(request),
        metadata={},
    )

    local_media = _resolve_local_media(request.content)
    if local_media is not None:
        raw.media_bytes, raw.metadata["local_filename"] = local_media

    search = CachingSearchProvider(RealSearchProvider(), _CACHE)
    image_search = (
        CachingImageSearchProvider(RealImageSearchProvider(), _CACHE)
        if request.input_type in ("image", "screenshot")
        else None
    )
    try:
        run = run_investigation(
            raw, search=search, image_search=image_search, parallel=True
        )
    finally:
        search.close()
        if image_search is not None:
            image_search.close()

    return map_run_to_investigation(run)


def _extract_text_for_request(request: InvestigationRequest) -> str | None:
    """The prose the claim extractor should see for this request.

    For `url` input the URL itself is not a claim: fetch the page and use its
    title/description/visible text instead. On fetch failure the run falls
    back to whatever text the user supplied (usually nothing), so a dead link
    still produces an auditable run against the bare URL.
    """
    if request.input_type == "url":
        try:
            content = fetch_url(
                request.content,
                timeout=settings.fetch_timeout_seconds,
                max_bytes=settings.fetch_max_bytes,
            )
        except UrlFetchError:
            return request.text or None
        return content.snippet()
    return request.text or None


_SAVED_FILE_RE = re.compile(r"^[0-9a-f]{12}\.[a-z0-9]{2,5}$")


def _resolve_local_media(content: str) -> tuple[bytes, str] | None:
    """Map an uploaded-media URL back to its saved bytes, if it is one.

    Uploaded files are served at `/uploads/<id>.<ext>`. When the submitted
    image is one of our own uploads we reverse-image-search it from the
    stored bytes (Yandex cannot reach `localhost` URLs), so the bytes are
    attached to the raw input for the image provider.
    """
    if not content.startswith("/uploads/"):
        return None
    filename = content.rsplit("/", 1)[-1]
    if not _SAVED_FILE_RE.match(filename):
        return None
    path = uploads_dir() / filename
    if not path.is_file():
        return None
    try:
        return path.read_bytes(), filename
    except OSError:
        return None
