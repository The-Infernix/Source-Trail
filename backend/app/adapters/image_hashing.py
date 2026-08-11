"""Perceptual hashing (dHash) so media matches can be evidenced in Phase D.

Pillow is optional at import time: hash comparison is pure Python, while
computing a hash from bytes requires image decoding (Pillow).
"""

import io

try:
    from PIL import Image

    _HAS_PIL = True
except ImportError:  # pragma: no cover
    Image = None
    _HAS_PIL = False


def available() -> bool:
    return _HAS_PIL


def dhash(data: bytes, size: int = 8) -> str:
    """Compute a 64-bit difference hash for image bytes (hex string).

    The image is scaled to (size+1) x size grayscale; each bit records
    whether a pixel is brighter than the pixel to its right.
    """
    if not _HAS_PIL:
        raise RuntimeError("Pillow is required to compute a perceptual hash")
    img = (
        Image.open(io.BytesIO(data))
        .convert("L")
        .resize((size + 1, size), Image.Resampling.LANCZOS)
    )
    px = img.load()
    bits = 0
    for y in range(size):
        for x in range(size):
            bits <<= 1
            if px[x, y] > px[x + 1, y]:
                bits |= 1
    width = size * size
    return f"{bits:0{width // 4}x}"


def hamming_distance(a: str, b: str) -> int:
    """Number of differing bits between two dHash hex strings."""
    if not a or not b:
        return -1
    return (int(a, 16) ^ int(b, 16)).bit_count()


def hashes_match(a: str, b: str, max_distance: int = 12) -> bool:
    """True when two hashes are close enough to be the same image.

    64-bit dHash: a distance of 12 (~19%) tolerates re-encoding and
    compression while still rejecting clearly different photos.
    """
    if not a or not b:
        return False
    return hamming_distance(a, b) <= max_distance


def perceptual_hash_url(client, url: str) -> str:
    """Download `url` and return its dHash, or empty string on failure."""
    if not _HAS_PIL:
        return ""
    try:
        response = client.get(url)
        if response.status_code != 200:
            return ""
        return dhash(response.content)
    except Exception:
        return ""
