from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field

InputType = Literal["text", "image", "screenshot", "url"]


class RawInput(BaseModel):
    """The raw input exactly as the user provided it."""

    type: InputType
    content: str
    extracted_text: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    visual_reference: str | None = None
    media_bytes: bytes | None = None


class NormalizedInput(BaseModel):
    """A canonical representation of what the user gave us.

    Phase A makes no judgment about truth. It only records the media type,
    the content, and any text the content yields (pasted text, OCR text, or
    nothing for a bare link/image).
    """

    type: InputType
    content: str
    extracted_text: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    visual_reference: str | None = None
    media_bytes: bytes | None = None


def clean_text(value: str | None) -> str:
    """Collapse whitespace and trim. Used by Phase A and Phase B."""
    if not value:
        return ""
    return re.sub(r"\s+", " ", value).strip()


def normalize_input(raw: RawInput) -> NormalizedInput:
    """Normalize any supported input into a common structure.

    Answers only: "what did the user give us?" It never decides whether the
    content is true or false.
    """
    content = clean_text(raw.content)
    if raw.type in ("text", "url") and not content:
        raise ValueError("content must not be blank for text/url input")

    extracted = clean_text(raw.extracted_text) or None

    visual_reference = raw.visual_reference
    if visual_reference is None and raw.type in ("image", "screenshot") and content:
        visual_reference = content

    if raw.type == "text" and extracted is None:
        extracted = content or None

    return NormalizedInput(
        type=raw.type,
        content=content,
        extracted_text=extracted,
        metadata=dict(raw.metadata),
        visual_reference=visual_reference,
        media_bytes=raw.media_bytes,
    )
