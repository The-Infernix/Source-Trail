import re

from pydantic import BaseModel

_ARCHIVE_REF_RE = re.compile(r"\b([A-Z0-9]*[A-Z][A-Z0-9]*[0-9][A-Z0-9]*)\b")


def extract_archive_reference(url: str | None) -> str | None:
    """Pull a likely archive reference code out of a URL.

    Matches token-like codes containing both letters and digits (e.g.
    GM1EA3V0CJ301) so plain slug words are ignored.
    """
    if not url:
        return None
    match = _ARCHIVE_REF_RE.search(url)
    return match.group(1) if match else None


class MediaIdentity(BaseModel):
    """A fingerprintable identity for the media under investigation.

    In production this will be a perceptual hash (D6). Until image hashing is
    wired in, the deterministic matcher relies on lighter fingerprints: the
    archive reference and the canonical media URL.
    """

    media_kind: str = "unknown"
    media_url: str | None = None
    archive_reference: str | None = None
    perceptual_hash: str | None = None
    fingerprints: list[str] = []

    @property
    def signals(self) -> list[str]:
        signals = list(self.fingerprints)
        if self.archive_reference:
            signals.append(self.archive_reference)
        if self.media_url:
            signals.append(self.media_url)
        return signals
