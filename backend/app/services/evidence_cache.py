"""Evidence cache: reuse previously discovered evidence across investigations.

Reverse-image and web searches are the slowest parts of a run, and they often
repeat (same claim -> same queries; same upload -> same reverse-image hits).
The cache is an on-disk, TTL-bounded store keyed by normalized query or media
hash. Served hits are labelled `cached=True` and get a note appended, so every
run stays auditable about which evidence was freshly retrieved and which was
reused.

Only outcomes that actually discovered evidence are cached. A transient
failure (rate limit, bot check, provider format drift) that returned zero
results must never become the cached answer that masks a later working run.

Caching is best-effort: a missing/unreadable cache file never fails a run.
"""

import hashlib
import json
import threading
import time
from pathlib import Path
from typing import Any

from app.domain.image_search import MediaSearchResponse
from app.domain.search import SearchResponse
from app.interfaces.image_search_provider import ImageSearchProvider
from app.interfaces.search_provider import SearchProvider


def _norm_query(query: str) -> str:
    return " ".join(query.strip().lower().split())


def _hash_media(data: bytes, media_url: str) -> str:
    """A stable key for one media reference (bytes take precedence)."""
    if data:
        return hashlib.sha256(data).hexdigest()
    return hashlib.sha256(media_url.encode("utf-8")).hexdigest()


class EvidenceCache:
    """Thread-safe, JSON-file-backed, TTL-bounded key/value store."""

    def __init__(
        self, path: str | None = None, ttl_seconds: int = 86400
    ) -> None:
        self._lock = threading.Lock()
        self._ttl = ttl_seconds
        self._path = Path(path) if path else None
        self._data: dict[str, dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        if self._path is None or not self._path.is_file():
            return
        try:
            self._data = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self._data = {}

    def _save(self) -> None:
        if self._path is None:
            return
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps(self._data), encoding="utf-8")
        except OSError:
            pass

    def get(self, key: str) -> Any | None:
        with self._lock:
            entry = self._data.get(key)
            if entry is None:
                return None
            if time.time() - entry["ts"] > self._ttl:
                self._data.pop(key, None)
                return None
            return entry["value"]

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._data[key] = {"ts": time.time(), "value": value}
        self._save()


class CachingSearchProvider:
    """SearchProvider wrapper that serves repeat queries from the cache."""

    def __init__(self, inner: SearchProvider, cache: EvidenceCache) -> None:
        self._inner = inner
        self._cache = cache

    def search(self, query: str, *, max_results: int = 5) -> SearchResponse:
        key = f"search:{_norm_query(query)}:{max_results}"
        cached = self._cache.get(key)
        if cached is not None:
            response = SearchResponse.model_validate(cached)
            for result in response.results:
                result.cached = True
            response.notes = [
                *response.notes,
                f"{len(response.results)} result(s) served from evidence cache.",
            ]
            return response
        response = self._inner.search(query, max_results=max_results)
        if response.results:
            self._cache.set(key, response.model_dump(mode="json"))
        return response

    def close(self) -> None:
        close = getattr(self._inner, "close", None)
        if close is not None:
            close()


class CachingImageSearchProvider:
    """ImageSearchProvider wrapper that serves repeat media from the cache."""

    def __init__(self, inner: ImageSearchProvider, cache: EvidenceCache) -> None:
        self._inner = inner
        self._cache = cache

    def search_image(
        self, media_url: str, *, max_results: int = 10
    ) -> MediaSearchResponse:
        key = f"image:{_hash_media(b"", media_url)}:{max_results}"
        return self._search(
            key,
            lambda: self._inner.search_image(media_url, max_results=max_results),
        )

    def search_image_bytes(
        self,
        data: bytes,
        *,
        filename: str = "upload.jpg",
        content_type: str = "image/jpeg",
        max_results: int = 10,
    ) -> MediaSearchResponse:
        key = f"image:{_hash_media(data, filename)}:{max_results}"
        return self._search(
            key,
            lambda: self._inner.search_image_bytes(
                data,
                filename=filename,
                content_type=content_type,
                max_results=max_results,
            ),
        )

    def _search(self, key: str, fetch: Any) -> MediaSearchResponse:
        cached = self._cache.get(key)
        if cached is not None:
            response = MediaSearchResponse.model_validate(cached)
            for result in response.results:
                result.cached = True
            response.notes = [
                *response.notes,
                f"{len(response.results)} result(s) served from evidence cache.",
            ]
            return response
        response = fetch()
        # Only outcomes that actually discovered evidence are cached. A failed
        # request, a JS-only landing shell, an empty result set, or a parse
        # failure can be transient (rate limits, bot checks, Yandex format
        # drift) and must never become the cached answer that masks a later
        # working run for the cache TTL.
        if response.results:
            self._cache.set(key, response.model_dump(mode="json"))
        return response

    def close(self) -> None:
        close = getattr(self._inner, "close", None)
        if close is not None:
            close()
