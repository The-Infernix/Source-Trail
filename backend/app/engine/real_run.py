"""Real-world investigation orchestration: A -> F with live providers.

This module is the engine's "no fixture" path. It accepts user input and
live search providers, runs the full pipeline, and returns everything it
observed and inferred. Ground truth is never read here; it is supplied
externally by an evaluator.
"""

from pydantic import BaseModel

from app.config import settings
from app.domain.claim import StructuredClaim
from app.domain.image_search import ImageSearchResult, MediaSearchResponse
from app.domain.media import MediaIdentity, extract_archive_reference
from app.domain.phase_b import PhaseBOutput
from app.domain.phase_c import PhaseCOutput
from app.domain.phase_c_args import PhaseCArgs
from app.domain.phase_d import PhaseDOutput
from app.domain.phase_d_args import PhaseDArgs
from app.domain.phase_e import PhaseEOutput
from app.domain.phase_e_args import PhaseEArgs
from app.domain.phase_f import PhaseFOutput
from app.domain.phase_f_args import PhaseFArgs
from app.domain.phase_g import PhaseGOutput
from app.domain.phase_g_args import PhaseGArgs
from app.domain.source import CandidateSource
from app.interfaces.image_search_provider import ImageSearchProvider
from app.interfaces.search_provider import SearchProvider
from app.services.ai_claim_extractor import extract_claim_with_ai
from app.services.input_service import NormalizedInput, RawInput, normalize_input
from app.services.phase_c_pipeline import run as run_phase_c_pipeline
from app.services.phase_d_pipeline import run as run_phase_d_pipeline
from app.services.phase_e_pipeline import run as run_phase_e_pipeline
from app.services.phase_f_pipeline import run as run_phase_f_pipeline
from app.services.phase_g_pipeline import run as run_phase_g_pipeline


class RealRunOutput(BaseModel):
    """Everything one real investigation observed and inferred, phase by phase."""

    raw: RawInput
    normalized: NormalizedInput
    structured_claim: StructuredClaim
    phase_c: PhaseCOutput
    image_matches: list[ImageSearchResult] = []
    phase_d: PhaseDOutput
    phase_e: PhaseEOutput
    phase_f: PhaseFOutput
    phase_g: PhaseGOutput
    notes: list[str] = []


def _merge_candidates(
    text_output: PhaseCOutput, image_candidates: list[CandidateSource]
) -> PhaseCOutput:
    merged = list(text_output.sources)
    seen = {c.url for c in merged}
    for candidate in image_candidates:
        if candidate.url in seen:
            continue
        seen.add(candidate.url)
        merged.append(candidate)
    return PhaseCOutput(
        structured_claim=text_output.structured_claim,
        queries=text_output.queries,
        sources=merged,
        coverage="primary" if merged else text_output.coverage,
        notes=text_output.notes,
    )


def run_investigation(
    raw: RawInput,
    *,
    search: SearchProvider | None = None,
    image_search: ImageSearchProvider | None = None,
    parallel: bool = True,
) -> RealRunOutput:
    """Run A -> F against live providers for one piece of user input.

    Phase A (normalize) and B (claim extraction) never read fixtures. Phase C
    uses the text `search` provider; reverse-image discovery is folded in as
    additional candidates so Phase D can match the same media visually.

    When both providers are present the text search and the reverse-image
    search are the two slowest, independent calls, so they run concurrently
    (`parallel=True`). The rest of the pipeline stays strictly sequential.
    """
    notes: list[str] = []

    normalized = normalize_input(raw)
    extraction = extract_claim_with_ai(normalized)
    claim = extraction.claim
    if extraction.provider == "gemini":
        notes.append(f"Screenshot understood via {settings.gemini_model}.")
    elif extraction.provider == "ollama":
        notes.append(
            f"Screenshot understood via local Ollama model {settings.ollama_model}."
        )
    phase_b = PhaseBOutput(structured_claim=claim, claims=[claim.claim])

    media_url = normalized.visual_reference

    def _image_query() -> MediaSearchResponse | None:
        """The reverse-image search for this run, or None when impossible."""
        if image_search is None or not media_url:
            return None
        if raw.media_bytes:
            filename = raw.metadata.get("local_filename", "upload.jpg")
            return image_search.search_image_bytes(
                raw.media_bytes, filename=filename
            )
        return image_search.search_image(media_url)

    def _text_query() -> PhaseCOutput:
        return run_phase_c_pipeline(
            PhaseCArgs(
                phase_b_output=phase_b,
                suggested_queries=extraction.suggested_queries,
            ),
            search_provider=search,
        )

    concurrent = (
        parallel and search is not None and image_search is not None and bool(media_url)
    )
    if concurrent:
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(max_workers=2) as pool:
            text_future = pool.submit(_text_query)
            image_future = pool.submit(_image_query)
            text_output = text_future.result()
            image_response = image_future.result()
    else:
        text_output = _text_query()
        image_response = _image_query()

    image_matches: list[ImageSearchResult] = []
    image_candidates: list[CandidateSource] = []
    query_hash = ""
    if image_response is not None:
        image_matches = image_response.results
        query_hash = image_response.query_hash
        claimed = phase_b.structured_claim.temporal_reference
        for match in image_matches:
            role = _role_for_visual_match(match, claimed)
            candidate = CandidateSource.from_image_search_result(match, role=role)
            if match.context and match.context.date:
                candidate.published = match.context.date
            image_candidates.append(candidate)
        image_candidates = _dedupe_image_candidates(image_candidates)
        if image_response.notes:
            notes.extend(image_response.notes)
    elif media_url is None:
        notes.append("No visual reference in input; reverse-image search skipped.")

    phase_c = _merge_candidates(text_output, image_candidates)

    input_media = None
    if media_url:
        input_media = MediaIdentity(
            media_kind="image",
            media_url=media_url,
            archive_reference=extract_archive_reference(media_url),
            perceptual_hash=query_hash,
        )

    phase_d = run_phase_d_pipeline(
        PhaseDArgs(
            phase_b_output=phase_b,
            phase_c_output=phase_c,
            input_media=input_media,
        )
    )
    phase_e = run_phase_e_pipeline(
        PhaseEArgs(phase_b_output=phase_b, phase_d_output=phase_d)
    )
    phase_f = run_phase_f_pipeline(
        PhaseFArgs(phase_d_output=phase_d, phase_e_output=phase_e)
    )
    phase_g = run_phase_g_pipeline(
        PhaseGArgs(
            phase_b_output=phase_b,
            phase_d_output=phase_d,
            phase_e_output=phase_e,
            phase_f_output=phase_f,
        )
    )

    return RealRunOutput(
        raw=raw,
        normalized=normalized,
        structured_claim=claim,
        phase_c=phase_c,
        image_matches=image_matches,
        phase_d=phase_d,
        phase_e=phase_e,
        phase_f=phase_f,
        phase_g=phase_g,
        notes=notes,
    )


def _role_for_visual_match(
    match: ImageSearchResult, claimed_date: str | None
) -> str | None:
    """Best-effort role hint for a reverse-image match, or None.

    A match is an origin candidate only when it carries a dated historical
    context that predates the claim (reverse-image search surfaces the
    earliest known copy of the media). Undated matches are left neutral so a
    2023 fact-check page is never mistaken for the 2014 origin.
    """
    if match.context is None or not match.context.date:
        return None
    if not claimed_date or match.context.date < claimed_date:
        return "origin"
    return None


def _context_richness(context: SourceContext | None) -> int:
    """How many usable context fields a match carries (0 = cannot anchor)."""
    if context is None:
        return 0
    return sum(
        1
        for value in (context.date, context.location, context.event, context.caption)
        if value
    )


def _dedupe_image_candidates(
    candidates: list[CandidateSource],
) -> list[CandidateSource]:
    """Collapse reverse-image copies of the same photo to one origin candidate.

    Candidates sharing a perceptual hash are the same image; the earliest
    dated copy is kept as the origin, the rest are dropped so the trail has
    exactly one origin node for Phase E to compare against. Undated copies are
    resolved toward the one that actually carries a usable context (location,
    event, caption) — a dated-less page that merely hosts the image cannot
    anchor a context comparison.
    """
    kept: list[CandidateSource] = []
    chosen: dict[str, CandidateSource] = {}
    for candidate in candidates:
        if not candidate.perceptual_hash:
            kept.append(candidate)
            continue
        current = chosen.get(candidate.perceptual_hash)
        if current is None:
            chosen[candidate.perceptual_hash] = candidate
            continue
        current_date = (current.context.date if current.context else None) or "9999"
        candidate_date = (candidate.context.date if candidate.context else None) or "9999"
        if candidate_date < current_date:
            chosen[candidate.perceptual_hash] = candidate
        elif candidate_date == current_date and _context_richness(
            candidate.context
        ) > _context_richness(current.context):
            chosen[candidate.perceptual_hash] = candidate
    kept.extend(chosen.values())
    return kept
