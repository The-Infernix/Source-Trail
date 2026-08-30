"""Real web-search provider backed by DuckDuckGo Lite with Yahoo failover.

DDG Lite returns server-rendered HTML (no JavaScript) and normally works from
networks where DuckDuckGo's main/HTML endpoints are rate-limited or blocked.
It is, however, aggressive about temporary IP blocks (HTTP 202). When that
happens the provider fails over to Yahoo Search, whose result pages are also
server-rendered. Results carry provider provenance and a retrieval timestamp.
"""

import html
import re
import time
from datetime import datetime, timezone
from urllib.parse import parse_qs, unquote, urlsplit, urlunsplit

import httpx

from app.domain.search import SearchResponse, SearchResult
from app.interfaces.search_provider import SearchProvider

_DDG_LITE_URL = "https://lite.duckduckgo.com/lite/"
_YAHOO_URL = "https://search.yahoo.com/search"
_DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

_LINK_RE = re.compile(r'<a rel="nofollow" href="([^"]+)"[^>]*>(.*?)</a>', re.DOTALL)
_SNIPPET_RE = re.compile(r"<td class='result-snippet'>(.*?)</td>", re.DOTALL)

_YAHOO_BLOCK_RE = re.compile(
    r"<li[^>]*>.*?"
    r'<a[^>]*href="(https://r\.search\.yahoo\.com/[^"]+)"[^>]*>'
    r"(.*?)</a>",
    re.DOTALL,
)
_YAHOO_TITLE_RE = re.compile(
    r'<h3[^>]*class="title[^"]*"[^>]*>(.*?)</h3>', re.DOTALL
)


def _clean(text: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", text or "")).strip()


def _infer_role(title: str, url: str) -> str | None:
    """Best-effort role inference from title/URL, or None.

    Only the clearest signal is used: fact-check articles are tagged so Phase D
    builds fact-check trail nodes that later phases count as corroboration.
    Everything else stays unlabeled so Phase D treats it neutrally.
    """
    haystack = f"{title} {url}".lower()
    if any(token in haystack for token in ("factcheck", "fact-check", "fact check", "hoax")):
        return "factcheck"
    return None


def _target_url(href: str) -> str:
    """Resolve a DDG redirect href to the underlying URL."""
    if href.startswith("//"):
        href = "https:" + href
    parts = urlsplit(href)
    if parts.scheme not in ("http", "https"):
        return ""
    query = parse_qs(parts.query)
    target = query.get("uddg", [None])[0]
    if target:
        return target
    return urlunsplit((parts.scheme, parts.netloc, parts.path, parts.query, ""))


def _yahoo_target(href: str) -> str:
    m = re.search(r"RU=([^/]+)", href)
    return unquote(m.group(1)) if m else ""


class _DuckDuckGoBackend:
    """Query DuckDuckGo Lite, retrying transient 202 rate-limit responses."""

    name = "DuckDuckGo Lite"

    def __init__(self, client: httpx.Client, retries: int, backoff: float) -> None:
        self._client = client
        self._retries = retries
        self._backoff = backoff

    def query(self, q: str, max_results: int) -> tuple[list[SearchResult], str | None]:
        last_status = 0
        last_error: Exception | None = None
        response = None
        for attempt in range(self._retries + 1):
            try:
                response = self._client.get(_DDG_LITE_URL, params={"q": q})
                last_status = response.status_code
                if response.status_code == 200:
                    break
            except httpx.HTTPError as exc:
                # A dropped/timed-out connection is a failure of this attempt,
                # not a reason to abort the whole investigation.
                last_error = exc
                last_status = 0
                response = None
            if attempt < self._retries:
                time.sleep(self._backoff * (attempt + 1))
        if last_status != 200 or response is None:
            if last_error is not None:
                return [], (
                    f"{self.name} is unreachable ({type(last_error).__name__}); "
                    "no results."
                )
            return [], f"{self.name} returned HTTP {last_status} (rate limited); no results."

        retrieved_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        links = _LINK_RE.findall(response.text)
        snippets = [_clean(s) for s in _SNIPPET_RE.findall(response.text)]
        results: list[SearchResult] = []
        seen: set[str] = set()
        for index, (href, title) in enumerate(links):
            url = _target_url(href)
            clean_title = _clean(title)
            if not url or not clean_title or url in seen:
                continue
            seen.add(url)
            results.append(
                SearchResult(
                    title=clean_title,
                    url=url,
                    snippet=snippets[index] if index < len(snippets) else "",
                    role=_infer_role(clean_title, url),
                    provider="real_search",
                    backend=self.name,
                    retrieved_at=retrieved_at,
                )
            )
            if len(results) >= max_results:
                break
        return results, None


class _YahooBackend:
    """Query Yahoo Search (server-rendered results page)."""

    name = "Yahoo Search"

    def __init__(self, client: httpx.Client) -> None:
        self._client = client

    def query(self, q: str, max_results: int) -> tuple[list[SearchResult], str | None]:
        try:
            response = self._client.get(_YAHOO_URL, params={"p": q})
        except httpx.HTTPError as exc:
            return [], f"{self.name} is unreachable ({type(exc).__name__})."
        if response.status_code != 200:
            return [], f"{self.name} returned HTTP {response.status_code}."

        retrieved_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        results: list[SearchResult] = []
        seen: set[str] = set()
        for href, body in _YAHOO_BLOCK_RE.findall(response.text):
            url = _yahoo_target(href)
            if not url.startswith("http"):
                continue
            title = ""
            title_match = _YAHOO_TITLE_RE.search(body)
            if title_match:
                title = _clean(title_match.group(1))
            if not title or url in seen:
                continue
            seen.add(url)
            results.append(
                SearchResult(
                    title=title,
                    url=url,
                    snippet="",
                    role=_infer_role(title, url),
                    provider="real_search",
                    backend=self.name,
                    retrieved_at=retrieved_at,
                )
            )
            if len(results) >= max_results:
                break
        return results, None


class RealSearchProvider(SearchProvider):
    """SearchProvider over DuckDuckGo Lite with automatic Yahoo failover.

    The provider's only job is query -> normalized results; phases C/D/E/F are
    never modified to accommodate it. Notes describe which backend served the
    response and any failures that occurred along the way.
    """

    provider_name = "real_search"

    def __init__(
        self,
        client: httpx.Client | None = None,
        *,
        retries: int = 4,
        timeout: float = 25.0,
        backoff: float = 1.5,
    ) -> None:
        self._client = client or httpx.Client(
            timeout=timeout,
            headers=_DEFAULT_HEADERS,
            follow_redirects=True,
        )
        self._retries = retries
        self._backoff = backoff
        self._ddg = _DuckDuckGoBackend(self._client, retries, backoff)
        self._yahoo = _YahooBackend(self._client)

    def search(self, query: str, *, max_results: int = 5) -> SearchResponse:
        notes: list[str] = []

        ddg_results, ddg_note = self._ddg.query(query, max_results)
        if ddg_results:
            return SearchResponse(query=query, results=ddg_results, notes=[])
        if ddg_note:
            notes.append(ddg_note)

        yahoo_results, yahoo_note = self._yahoo.query(query, max_results)
        if yahoo_results:
            notes.append(f"Fell back to {self._yahoo.name} (provider: real_search).")
            return SearchResponse(query=query, results=yahoo_results, notes=notes)
        if yahoo_note:
            notes.append(yahoo_note)
        return SearchResponse(query=query, results=[], notes=notes)

    def close(self) -> None:
        self._client.close()
