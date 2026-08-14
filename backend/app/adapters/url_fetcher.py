"""Fetch a URL and extract its title, description and visible text.

Used when the user pastes a link: Phase A turns the bare URL into real prose
so the claim extractor has something to work with instead of a bare link.
Pure stdlib on purpose (urllib + html.parser) — no HTTP client, no HTML
library, no parsing dependency beyond what ships with Python.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from email.message import EmailMessage
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

_MAX_BYTES = 2 * 1024 * 1024
_DEFAULT_TIMEOUT = 15.0
_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

_SKIP_TAGS = {"script", "style", "noscript", "svg", "iframe", "template"}
_WHITESPACE_RE = re.compile(r"\s+")
_META_CHARSET_RE = re.compile(
    rb"<meta[^>]+charset\s*=\s*[\"']?\s*([A-Za-z0-9_\-]+)", re.IGNORECASE
)


class UrlFetchError(Exception):
    """The URL could not be fetched or decoded into usable content."""


@dataclass
class UrlContent:
    """Title, description and visible text extracted from a fetched page."""

    url: str
    title: str = ""
    description: str = ""
    text: str = ""
    content_type: str = ""

    def snippet(self, limit: int = 1200) -> str:
        """A compact prose block for claim extraction.

        Prefers the strongest signal first: title, then description, then the
        visible page text. Whitespace is collapsed so downstream tokenization
        stays clean.
        """
        joined = _WHITESPACE_RE.sub(
            " ", " ".join(p for p in (self.title, self.description, self.text) if p)
        ).strip()
        return joined[:limit]


class _PageParser(HTMLParser):
    """Minimal HTML reader: title, meta description/OG tags, visible text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.description = ""
        self.text_parts: list[str] = []
        self._in_skip = 0
        self._in_title = False
        self._in_body = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _SKIP_TAGS:
            self._in_skip += 1
        elif tag == "title":
            self._in_title = True
        elif tag == "body":
            self._in_body = True
        elif tag == "meta":
            self._collect_meta(dict(attrs))

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP_TAGS and self._in_skip:
            self._in_skip -= 1
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_skip:
            return
        if self._in_title:
            self.title += data
            return
        if self._in_body:
            self.text_parts.append(data)

    def _collect_meta(self, attrs: dict[str, str | None]) -> None:
        name = (attrs.get("name") or attrs.get("property") or "").strip().lower()
        content = (attrs.get("content") or "").strip()
        if not name or not content:
            return
        if name == "description" and not self.description:
            self.description = content
        elif name in ("og:description", "twitter:description") and not self.description:
            self.description = content


def _charset_from_content_type(content_type: str) -> str | None:
    message = EmailMessage()
    message["Content-Type"] = content_type
    try:
        return message.get_content_charset()
    except (KeyError, ValueError):
        return None


def _decode(raw: bytes, content_type: str) -> str:
    charset = _charset_from_content_type(content_type)
    if not charset:
        meta = _META_CHARSET_RE.search(raw[:2048])
        if meta:
            charset = meta.group(1).decode("ascii", "ignore")
    for candidate in (charset, "utf-8", "latin-1"):
        if not candidate:
            continue
        try:
            return raw.decode(candidate)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw.decode("utf-8", errors="replace")


def fetch_url(
    url: str,
    *,
    timeout: float = _DEFAULT_TIMEOUT,
    max_bytes: int = _MAX_BYTES,
) -> UrlContent:
    """Fetch `url` and return its extracted title/description/visible text.

    Raises `UrlFetchError` when the URL is invalid, unreachable, returns a
    non-2xx status, or is too large to read. Only http/https URLs are allowed.
    """
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise UrlFetchError(f"Unsupported or invalid URL: {url}")

    request = Request(
        url,
        headers={
            "User-Agent": _USER_AGENT,
            "Accept": (
                "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
            ),
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            content_type = response.headers.get("Content-Type", "")
            final_url = response.geturl()
            raw = response.read(max_bytes + 1)
    except HTTPError as exc:
        raise UrlFetchError(f"HTTP {exc.code} for {url}") from exc
    except (URLError, OSError, ValueError, TimeoutError) as exc:
        raise UrlFetchError(f"Could not fetch {url}: {exc}") from exc

    if not raw:
        raise UrlFetchError(f"Empty response for {url}")
    if len(raw) > max_bytes:
        raise UrlFetchError(f"Response for {url} exceeds {max_bytes} bytes")

    page = _decode(raw, content_type)
    parser = _PageParser()
    try:
        parser.feed(page)
    except Exception:
        raise UrlFetchError(f"Could not parse HTML for {url}")

    return UrlContent(
        url=final_url,
        title=_WHITESPACE_RE.sub(" ", parser.title).strip(),
        description=_WHITESPACE_RE.sub(" ", parser.description).strip(),
        text=_WHITESPACE_RE.sub(" ", " ".join(parser.text_parts)).strip()[:8000],
        content_type=content_type,
    )
