"""Optional OCR for uploaded screenshots.

`pytesseract` is an optional dependency: when it (or the tesseract binary it
wraps) is missing, OCR degrades to an empty string so uploads still work and
the investigation never depends on a system package.
"""

from __future__ import annotations

import io

try:
    from PIL import Image

    _HAS_PIL = True
except ImportError:  # pragma: no cover
    Image = None
    _HAS_PIL = False

try:
    import pytesseract

    _HAS_PYTESSERACT = True
except ImportError:  # pragma: no cover
    pytesseract = None
    _HAS_PYTESSERACT = False


def available() -> bool:
    """True when OCR (Pillow + pytesseract + the tesseract binary) works."""
    return _HAS_PIL and _HAS_PYTESSERACT


def ocr_image(data: bytes) -> str:
    """Return OCR text for image bytes, or "" when OCR is unavailable."""
    if not _HAS_PIL or not _HAS_PYTESSERACT:
        return ""
    try:
        text = pytesseract.image_to_string(Image.open(io.BytesIO(data)))
    except Exception:
        return ""
    return text.strip()
