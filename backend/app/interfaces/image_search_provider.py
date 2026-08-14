from typing import Protocol

from app.domain.image_search import MediaSearchResponse


class ImageSearchProvider(Protocol):
    """Reverse-image discovery: a media reference -> visually matching pages.

    This is the image-side sibling of SearchProvider. Providers return
    matched pages with provenance and, where possible, a perceptual hash so a
    later phase can reason about the media match independently.
    """

    def search_image(
        self, media_url: str, *, max_results: int = 10
    ) -> MediaSearchResponse: ...

    def search_image_bytes(
        self,
        data: bytes,
        *,
        filename: str = "upload.jpg",
        content_type: str = "image/jpeg",
        max_results: int = 10,
    ) -> MediaSearchResponse: ...
