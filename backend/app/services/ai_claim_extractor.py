"""Vision claim extraction backed by Google Gemini or a local Ollama model.

Phase B reads a screenshot the way a person would: the vision model transcribes
the platform, author and text on screen, describes the media, and produces a
structured claim plus search queries. The deterministic engine (D/E/F) is never
touched — this only replaces how Phase B understands the input.

Provider selection follows `VISION_PROVIDER`:
  * "gemini" -> Google Gemini vision (requires a valid `GEMINI_API_KEY`)
  * "ollama" -> a local Ollama vision model (`OLLAMA_MODEL`, no key, no cloud)
  * "none"   -> always the built-in rule-based extractor

Availability is intentionally permissive:
  * selected provider has no credentials / is offline / fails / returns junk
    -> rule-based `extract_claim` (no network for "none")
  * no image bytes (text/url input) -> rule-based `extract_claim` (no vision)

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
from app.services.claim_decomposition import decompose_claim
from app.services.claim_extractor import extract_claim
from app.services.input_service import NormalizedInput

_GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

# The deterministic extractor is the only path for non-vision input.
_RULE_BASED = "rule-based"
_GEMINI = "gemini"
_OLLAMA = "ollama"

_MIME_BY_EXT = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".bmp": "image/bmp",
}

_JSON_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$")
_JSON_BRACES_RE = re.compile(r"\{.*\}", re.DOTALL)


def _extract_json_payload(text: str) -> dict:
    """Turn a vision model's raw output into a JSON dict.

    Models sometimes wrap the payload in a fenced block or tack on prose
    around it, so try the strict parse first, then a best-effort grab of the
    outermost `{...}` object. Raises ValueError when nothing usable remains.
    """
    for candidate in (text.strip(), _JSON_FENCE_RE.sub("", text.strip())):
        if not candidate:
            continue
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    match = _JSON_BRACES_RE.search(text)
    if match:
        try:
            parsed = json.loads(match.group(0))
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    raise ValueError(f"vision output is not JSON: {text[:200]!r}")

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

    Routes Phase B vision through the configured provider (`VISION_PROVIDER`):
    Gemini or a local Ollama model. When the provider is unavailable or fails,
    falls back to the rule-based extractor with no queries. Text/url input
    never touches a vision provider (no image bytes).
    """
    provider = (settings.vision_provider or _GEMINI).lower()
    if not normalized.media_bytes:
        return _rule_based_outcome(normalized)

    if provider == _OLLAMA:
        try:
            return _extract_via_ollama(normalized)
        except Exception:
            # Never let a model outage take down an investigation.
            return _rule_based_outcome(normalized)

    if provider == _GEMINI and settings.gemini_api_key:
        try:
            return _extract_via_gemini(normalized)
        except Exception:
            # Never let a model outage take down an investigation.
            return _rule_based_outcome(normalized)

    return _rule_based_outcome(normalized)


def _rule_based_outcome(normalized: NormalizedInput) -> ExtractionOutcome:
    if normalized.type in ("image", "screenshot") and not normalized.extracted_text:
        return _no_text_outcome(normalized)
    return ExtractionOutcome(claim=extract_claim(normalized), provider=_RULE_BASED)


# Display text for a media upload that carries no readable text (no caption,
# no OCR, no vision output). The internal upload URL must never become the
# claim, and the string is deliberately non-searchable so Phase C does not run
# a text search on it — reverse-image search is the only meaningful avenue.
_NO_TEXT_CLAIM = "A submitted image with no readable text or caption"


def _no_text_outcome(normalized: NormalizedInput) -> ExtractionOutcome:
    claim = StructuredClaim(
        claim=_NO_TEXT_CLAIM,
        entities=[],
        location=None,
        event=None,
        temporal_reference=None,
        claim_type="unclear",
        searchable=False,
    )
    claim.components = decompose_claim(claim, normalized.type)
    return ExtractionOutcome(claim=claim, provider=_RULE_BASED)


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
    payload = _extract_json_payload(text)
    return _build_outcome(payload, normalized, provider=_GEMINI)


def _extract_via_ollama(normalized: NormalizedInput) -> ExtractionOutcome:
    """Phase B vision through a local Ollama model (`/api/chat`).

    The image travels as a base64 data URI in the user message. Ollama's
    `format: "json"` forces JSON output so the shared schema parser applies,
    and `stream: false` keeps this a single synchronous request.
    """
    image = base64.b64encode(normalized.media_bytes).decode("ascii")
    user_hint = (
        f"The user provided this caption/claim: {normalized.extracted_text}"
        if normalized.extracted_text
        else "No caption was provided; read the claim from the image itself."
    )

    body = {
        "model": settings.ollama_model,
        "messages": [
            {"role": "system", "content": _SYSTEM_INSTRUCTION},
            {"role": "user", "content": user_hint, "images": [image]},
        ],
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.2},
    }

    url = settings.ollama_url.rstrip("/") + "/api/chat"
    with httpx.Client(timeout=settings.ollama_timeout_seconds) as client:
        response = client.post(url, json=body)
        response.raise_for_status()
        data = response.json()

    text = data["message"]["content"]
    payload = _extract_json_payload(text)
    return _build_outcome(payload, normalized, provider=_OLLAMA)


def _build_outcome(
    payload: dict, normalized: NormalizedInput, *, provider: str
) -> ExtractionOutcome:
    """Turn a vision model's JSON payload into a StructuredClaim + queries.

    Shared by every vision provider so Gemini and Ollama speak the same Phase B
    contract; only the network call differs.
    """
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
    claim.components = decompose_claim(claim, normalized.type)
    queries = [
        q for q in (payload.get("suggested_queries") or []) if isinstance(q, str)
    ][:4]
    return ExtractionOutcome(
        claim=claim, suggested_queries=queries, provider=provider
    )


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
