from app.adapters.real_image_search_provider import RealImageSearchProvider
from app.adapters.real_search_provider import RealSearchProvider
from app.config import settings
from app.engine.real_run import run_investigation
from app.schemas.investigation import Investigation, InvestigationRequest
from app.services.input_service import RawInput
from app.services.investigation_mapper import map_run_to_investigation

MOCK_INVESTIGATION = Investigation(
    id="demo-vizag-earthquake",
    claim="This photograph shows today's earthquake in Vizag.",
    entities=["Vizag", "Earthquake", "Today"],
    assessment="MISLEADING_CONTEXT",
    assessmentLabel="Misleading Context",
    summary=(
        "The media is authentic, but the current claim is misleading. The image "
        "was originally published in January 2024 covering a different earthquake."
    ),
    originalSource={
        "label": "Original news photograph",
        "date": "January 12, 2024",
        "location": "Noto Peninsula, Japan",
        "caption": "Rescue teams after the Noto Peninsula earthquake",
        "source": "Kyodo News",
    },
    currentContext={
        "label": "Viral social post",
        "date": "August 10, 2026",
        "location": "Vizag, India",
        "caption": "This photo shows today's earthquake in Vizag",
        "source": "Instagram",
    },
    changes=[
        {
            "dimension": "Date",
            "original": "January 12, 2024",
            "current": "August 10, 2026",
            "type": "changed",
        },
        {
            "dimension": "Location",
            "original": "Noto Peninsula, Japan",
            "current": "Vizag, India",
            "type": "changed",
        },
        {
            "dimension": "Caption",
            "original": "Rescue teams after the Noto Peninsula earthquake",
            "current": "This photo shows today's earthquake in Vizag",
            "type": "changed",
        },
        {
            "dimension": "Event",
            "original": "Noto Peninsula earthquake",
            "current": "Earthquake in Vizag",
            "type": "changed",
        },
    ],
    trail=[
        {
            "label": "Original photograph",
            "detail": "Noto Peninsula earthquake — January 12, 2024",
            "kind": "origin",
        },
        {
            "label": "Kyodo News article",
            "detail": "First publication using the photograph",
            "kind": "article",
        },
        {
            "label": "Facebook post",
            "detail": "Photo reposted with new caption",
            "kind": "social",
        },
        {
            "label": "Instagram reel",
            "detail": "Re-captioned as 'today's earthquake'",
            "kind": "social",
        },
        {
            "label": "Viral WhatsApp screenshot",
            "detail": "Shared as breaking news — August 10, 2026",
            "kind": "viral",
        },
    ],
    sourceIndependence={
        "conclusion": (
            "4 posts appear to trace back to the same original source. "
            "These are not 4 independent confirmations."
        ),
        "posts": [
            {"name": "WhatsApp forward", "note": "Repost of the Instagram reel"},
            {"name": "Instagram reel", "note": "Repost of the Facebook post"},
            {"name": "Facebook post", "note": "Repost of the Kyodo News article"},
            {"name": "Kyodo News article", "note": "Original source"},
        ],
    },
    evidence={
        "primary": [
            {
                "title": "Original Kyodo News article (January 12, 2024)",
                "description": (
                    "The photograph first appeared in coverage of the Noto "
                    "Peninsula earthquake in Japan in January 2024."
                ),
                "source": "Kyodo News",
            }
        ],
        "supporting": [
            {
                "title": "Independent reporting on the Noto earthquake",
                "description": (
                    "Multiple reputable outlets covered the same January 2024 "
                    "event, confirming the image's true origin and date."
                ),
                "source": "Reuters / BBC / NHK",
            }
        ],
        "conflicting": [
            {
                "title": "No credible reporting of a Vizag earthquake on August 10, 2026",
                "description": (
                    "We could not find any reputable source reporting an "
                    "earthquake in Vizag on the claimed date."
                ),
            }
        ],
    },
    learning={
        "whatHappened": (
            "This image is genuine, but it was originally published in January "
            "2024 covering a different earthquake."
        ),
        "whyMisleading": (
            "The current post re-assigns the image to a different event, date, "
            "and location — an example of false context."
        ),
        "techniques": ["Reverse-image search", "Source tracing", "Date comparison"],
        "takeaway": (
            "An authentic image does not automatically authenticate the claim "
            "attached to it."
        ),
        "nextTime": 'Ask: "Where did this image originally appear?"',
    },
)


def create_investigation(request: InvestigationRequest) -> Investigation:
    """Create an investigation for the given input.

    Two modes, switched by `REAL_ENGINE` (see `app/config.py`):

    - mock mode (default): returns the bundled demo investigation so the UI
      can be developed, demoed and tested offline.
    - real mode: runs the actual A -> F pipeline (input -> claim extraction ->
      source discovery -> source trail -> context analysis -> verification)
      against live web providers, then maps the phase outputs into the same
      frontend contract. Phase G (the verdict) is deliberately not part of
      this path yet, so the result carries `assessment="NO_VERDICT"`.
    """
    if not settings.real_engine:
        return MOCK_INVESTIGATION

    raw = RawInput(
        type=request.input_type,
        content=request.content,
        extracted_text=request.text or None,
    )

    search = RealSearchProvider()
    image_search = (
        RealImageSearchProvider()
        if request.input_type in ("image", "screenshot")
        else None
    )
    try:
        run = run_investigation(raw, search=search, image_search=image_search)
    finally:
        search.close()
        if image_search is not None:
            image_search.close()

    return map_run_to_investigation(run)
