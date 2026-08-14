"""Vision claim extraction backed by Google Gemini, with deterministic fallback.

Phase B reads a screenshot the way a person would: the vision model transcribes
the platform, author and text on screen, describes the media, and produces a
structured claim plus search queries. The deterministic engine (D/E/F) is never
touched — this only replaces how Phase B understands the input.

Availability is intentionally permissive:
  * no `GEMINI_API_KEY` configured  -> rule-based `extract_claim` (no network)
  * no image bytes (text/url input) -> rule-based `extract_claim` (no vision)
  * Gemini call fails or returns junk -> rule-based `extract_claim`

So a missing key, offline run, or dead endpoint never blocks an investigation.
"""

from __future__ import annotations

import base64
import json
import re

import httpx
from pydantic import BaseModel

from app.config import settings
from app.domain.claim import StructuredClaim
from app.services.claim_extractor import extract_claim
from app.services.input_service import NormalizedInput

_GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

# The deterministic extractor is the only path for non-vision input.
_RULE_BASED = "rule-based"
_GEMINI = "gemini"

_MIME_BY_EXT = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".bmp": "image/bmp",
}

_JSON_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$")

_SYSTEM_INSTRUCTION = """You are the Phase B step of a media provenance engine.

Look at the screenshot. Transcribe what is on screen — the platform (e.g.
Instagram, X, WhatsApp), the author/handle if visible, and any text including
the caption — then describe the media itself (what the photo/video shows).
Finally, extract the claim the post is making.

Return ONLY JSON with exactly these fields:
{
  "claim": "one sentence stating the claim the post makes, e.g. 'This photograph shows today's earthquake in Vizag'",
  "entities": ["notable names, places and organizations"],
  "location": "the place the claim refers to, or null",
  "event": "the event type, e.g. 'earthquake', 'mudslide', or null",
  "temporal_reference": "the date the claim says this happened, as YYYY-MM-DD or YYYY, or null",
  "claim_type": "one of: event_attribution, quote_attribution, identity_attribute, claim_about_media, rumor, opinion, recommendation, unclear",
  "suggested_queries": ["2 to 4 web search queries that would find the origin of this media or evidence about this claim"]
}

Rules:
- Do not judge truth. Do not say whether the claim is true or false.
- If the user typed a caption, treat it as the claim being investigated.
- If nothing on screen is claim-like, set claim_type to "unclear" but still
  describe the media and suggest origin-search queries.
- Entity names are case-sensitive and should be the most common written form.
"""


class ExtractionOutcome(BaseModel):
    """What Phase B produced and how (used for provenance notes)."""

    claim: StructuredClaim
    suggested_queries: list[str] = []
    provider: str = _RULE_BASED


def extract_claim_with_ai(normalized: NormalizedInput) -> ExtractionOutcome:
    """Structured claim + search queries for `normalized`.

    Uses Gemini vision when a key and image bytes are available; otherwise
    falls back to the rule-based extractor with no queries.
    """
    if not settings.gemini_api_key or not normalized.media_bytes:
        return _rule_based_outcome(normalized)
    try:
        return _extract_via_gemini(normalized)
    except Exception:
        # Never let a model outage take down an investigation.
        return _rule_based_outcome(normalized)


def _rule_based_outcome(normalized: NormalizedInput) -> ExtractionOutcome:
    return ExtractionOutcome(claim=extract_claim(normalized), provider=_RULE_BASED)


def _extract_via_gemini(normalized: NormalizedInput) -> ExtractionOutcome:
    image = base64.b64encode(normalized.media_bytes).decode("ascii")
    mime = _guess_mime(normalized.media_bytes, normalized.metadata)
    user_hint = (
        f"The user provided this caption/claim: {normalized.extracted_text}"
        if normalized.extracted_text
        else "No caption was provided; read the claim from the image itself."
    )

    body = {
        "contents": [
            {
                "parts": [
                    {"inline_data": {"mime_type": mime, "data": image}},
                    {"text": user_hint},
                ]
            }
        ],
        "system_instruction": {"parts": [{"text": _SYSTEM_INSTRUCTION}]},
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.2,
        },
    }

    url = _GEMINI_URL.format(model=settings.gemini_model)
    with httpx.Client(timeout=settings.gemini_timeout_seconds) as client:
        response = client.post(
            url,
            params={"key": settings.gemini_api_key},
            json=body,
        )
        response.raise_for_status()
        data = response.json()

    text = data["candidates"][0]["content"]["parts"][0]["text"]
    payload = json.loads(_JSON_FENCE_RE.sub("", text.strip()))

    claim = StructuredClaim.model_validate(
        {
            "claim": payload.get("claim") or normalized.extracted_text or "",
            "entities": payload.get("entities") or [],
            "location": payload.get("location"),
            "event": payload.get("event"),
            "temporal_reference": payload.get("temporal_reference"),
            "claim_type": payload.get("claim_type") or "unclear",
        }
    )
    queries = [
        q for q in (payload.get("suggested_queries") or []) if isinstance(q, str)
    ][:4]

    return ExtractionOutcome(claim=claim, suggested_queries=queries, provider=_GEMINI)


def _guess_mime(data: bytes, metadata: dict) -> str:
    """Best-effort content type for image bytes (magic bytes, then extension)."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"GIF87a") or data.startswith(b"GIF89a"):
        return "image/gif"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    if data.startswith(b"BM"):
        return "image/bmp"

    filename = str(metadata.get("local_filename") or "")
    extension = filename[filename.rfind("."):].lower()
    return _MIME_BY_EXT.get(extension, "image/jpeg")
