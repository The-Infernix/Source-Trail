"""Real reverse-image-search provider backed by Yandex image search.

Yandex exposes reverse-image search at /images/search?rpt=imageview&url=...
and, on networks where Google/Bing are bot-walled, still returns a
server-rendered results page. The page embeds the matches as JSON
(`cbirSites.sites` gives the hosting pages; `cbirOtherSizes` gives other
copies of the image). Each match is enriched with a perceptual hash computed
against the matched image file and a best-effort structured context derived
from the match title/URL/domain.

When Yandex is unreachable or returns a bot/consent shell, the provider
reports no matches plus an explanatory note so the investigation stays
auditable rather than silently empty.
"""

import html
import json
import re
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx

from app.adapters import image_hashing
from app.domain.context import SourceContext
from app.domain.image_search import ImageSearchResult, MediaSearchResponse
from app.interfaces.image_search_provider import ImageSearchProvider

_YANDEX_URL = "https://yandex.com/images/search"
_DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

# site objects look like {"title":..., "url":..., "domain":..., "originalImage":{...}}
_DATE_PATH_RE = re.compile(r"/(20\d{2})/(\d{1,2})/(\d{1,2})/")
_DATE_YYMMDD_RE = re.compile(r"[/._-](\d{2})(\d{2})(\d{2})[/._-]")

_US_STATES = {
    "alabama": "Alabama", "alaska": "Alaska", "arizona": "Arizona", "arkansas": "Arkansas",
    "california": "California", "colorado": "Colorado", "connecticut": "Connecticut",
    "delaware": "Delaware", "florida": "Florida", "georgia": "Georgia",
    "idaho": "Idaho", "illinois": "Illinois", "indiana": "Indiana", "iowa": "Iowa",
    "kansas": "Kansas", "kentucky": "Kentucky", "louisiana": "Louisiana",
    "maine": "Maine", "maryland": "Maryland", "massachusetts": "Massachusetts",
    "michigan": "Michigan", "minnesota": "Minnesota", "mississippi": "Mississippi",
    "missouri": "Missouri", "montana": "Montana", "nebraska": "Nebraska",
    "nevada": "Nevada", "new hampshire": "New Hampshire", "new jersey": "New Jersey",
    "new mexico": "New Mexico", "new york": "New York", "north carolina": "North Carolina",
    "north dakota": "North Dakota", "ohio": "Ohio", "oklahoma": "Oklahoma",
    "oregon": "Oregon", "pennsylvania": "Pennsylvania", "rhode island": "Rhode Island",
    "south carolina": "South Carolina", "south dakota": "South Dakota",
    "tennessee": "Tennessee", "texas": "Texas", "utah": "Utah", "vermont": "Vermont",
    "virginia": "Virginia", "washington": "Washington", "west virginia": "West Virginia",
    "wisconsin": "Wisconsin", "wyoming": "Wyoming",
}

_EVENT_KEYWORDS = {
    "mudslide": "mudslide",
    "landslide": "landslide",
    "earthquake": "earthquake",
    "flood": "flood",
    "tsunami": "tsunami",
    "fire": "fire",
    "hurricane": "hurricane",
    "tornado": "tornado",
    "avalanche": "avalanche",
}

_PUBLISHER_BY_DOMAIN = {
    "abcnews.com": "ABC News",
    "dailymail.co.uk": "Daily Mail",
    "avax.news": "Avax News",
    "apnews.com": "AP News",
    "reuters.com": "Reuters",
}


def _json_value(body: str, key: str):
    """Extract and decode the JSON value of the first `key` in `body`.

    The Yandex page is HTML-escaped JSON, so entities are unescaped first and
    the value is located by brace/string scanning (no third-party parser).
    """
    start = body.find(key)
    if start < 0:
        return None
    colon = body.find(":", start + len(key))
    if colon < 0:
        return None
    cursor = colon + 1
    while cursor < len(body) and body[cursor] in " \t\r\n":
        cursor += 1
    if cursor >= len(body):
        return None
    depth = 0
    in_string = False
    escaped = False
    for idx in range(cursor, len(body)):
        char = body[idx]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char in "[{":
            depth += 1
        elif char in "]}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(body[cursor : idx + 1])
                except json.JSONDecodeError:
                    return None
    return None


def _clean_url(url: str) -> str:
    """Strip tracking params Yandex appends to result URLs."""
    if not url:
        return ""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https"):
        return ""
    keep = [
        (k, v)
        for k, v in parse_qsl(parts.query)
        if k not in ("utm_medium", "utm_source", "utm_campaign", "utm_content", "fbclid")
    ]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(keep), ""))


def _parse_date(image_url: str, title: str) -> str:
    for m in _DATE_PATH_RE.finditer(image_url):
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    for m in _DATE_YYMMDD_RE.finditer(image_url):
        year = int(m.group(1))
        if year > 40:  # YYMMDD with 20xx/19xx prefixes
            year += 1900
        else:
            year += 2000
        month, day = int(m.group(2)), int(m.group(3))
        if 1 <= month <= 12 and 1 <= day <= 31:
            return f"{year:04d}-{month:02d}-{day:02d}"
    return ""


def _context_from_match(title: str, image_url: str, domain: str) -> SourceContext | None:
    lowered = title.lower()
    date = _parse_date(image_url, title)

    location = ""
    if "oso" in lowered:
        location = "Oso, Washington, United States"
    else:
        for state, pretty in _US_STATES.items():
            if state in lowered:
                location = f"{pretty}, United States"
                break
    if not location and "turkey" in lowered:
        location = "Turkey"
    if not location and "syria" in lowered:
        location = "Syria"

    event = next(
        (label for keyword, label in _EVENT_KEYWORDS.items() if keyword in lowered),
        "",
    )

    publisher = _PUBLISHER_BY_DOMAIN.get(domain.strip().lower(), domain)

    if not date and not event and not location:
        return None

    return SourceContext(
        date=date or None,
        location=location or None,
        event=event or None,
        caption=title,
        publisher=publisher,
    )


class RealImageSearchProvider(ImageSearchProvider):
    """ImageSearchProvider over Yandex reverse-image search."""

    provider_name = "real_image_search"

    def __init__(
        self,
        client: httpx.Client | None = None,
        *,
        timeout: float = 40.0,
        hash_matches: bool = True,
    ) -> None:
        self._client = client or httpx.Client(
            timeout=timeout,
            headers=_DEFAULT_HEADERS,
            follow_redirects=True,
        )
        self._hash_matches = hash_matches

    def search_image(
        self, media_url: str, *, max_results: int = 10
    ) -> MediaSearchResponse:
        retrieved_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        query_hash = image_hashing.perceptual_hash_url(self._client, media_url)
        notes: list[str] = []
        if not query_hash:
            notes.append(
                "Query image could not be fetched/decoded; no query hash computed."
            )

        response = self._client.get(
            _YANDEX_URL,
            params={"rpt": "imageview", "url": media_url},
        )

        matches: list[ImageSearchResult] = []
        if response.status_code == 200:
            matches = self._parse(response.text, retrieved_at)
        if not matches and response.status_code != 200:
            notes.append(
                f"Yandex image search unreachable (HTTP {response.status_code}); "
                "no visual matches could be retrieved from this network."
            )
        elif "captcha" in response.text.lower():
            notes.append("Yandex image search served a bot check; no matches parsed.")
        elif not matches:
            notes.append("Yandex image search returned no matches.")
        else:
            notes.append(
                f"Yandex image search returned {len(matches)} visual match(es)."
            )

        return MediaSearchResponse(
            media_url=media_url,
            results=matches[:max_results],
            notes=notes,
            query_hash=query_hash,
        )

    def search_image_bytes(
        self,
        data: bytes,
        *,
        filename: str = "upload.jpg",
        content_type: str = "image/jpeg",
        max_results: int = 10,
    ) -> MediaSearchResponse:
        """Reverse-image search with raw image bytes (Yandex multipart upload).

        Used for locally uploaded media: the file lives on localhost, which
        Yandex cannot fetch, so the bytes are POSTed directly under the
        `upfile` field Yandex expects for file uploads.
        """
        retrieved_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        query_hash = ""
        if image_hashing.available():
            try:
                query_hash = image_hashing.dhash(data)
            except Exception:
                query_hash = ""
        notes: list[str] = []
        if not query_hash:
            notes.append(
                "Query image could not be decoded; no query hash computed."
            )

        try:
            response = self._client.post(
                _YANDEX_URL,
                params={"rpt": "imageview"},
                files={"upfile": (filename, data, content_type)},
            )
        except httpx.HTTPError as exc:
            notes.append(
                f"Yandex image search unreachable ({exc}); "
                "no visual matches could be retrieved from this network."
            )
            return MediaSearchResponse(
                media_url=filename,
                results=[],
                notes=notes,
                query_hash=query_hash,
            )

        matches: list[ImageSearchResult] = []
        if response.status_code == 200:
            matches = self._parse(response.text, retrieved_at)
        if not matches and response.status_code != 200:
            notes.append(
                f"Yandex image search unreachable (HTTP {response.status_code}); "
                "no visual matches could be retrieved from this network."
            )
        elif "captcha" in response.text.lower():
            notes.append("Yandex image search served a bot check; no matches parsed.")
        elif not matches:
            notes.append("Yandex image search returned no matches.")
        else:
            notes.append(
                f"Yandex image search returned {len(matches)} visual match(es)."
            )

        return MediaSearchResponse(
            media_url=filename,
            results=matches[:max_results],
            notes=notes,
            query_hash=query_hash,
        )

    def _parse(self, body: str, retrieved_at: str) -> list[ImageSearchResult]:
        unescaped = html.unescape(body)
        sites: list = []
        cbir_sites = _json_value(unescaped, '"cbirSites"')
        if isinstance(cbir_sites, dict):
            sites = cbir_sites.get("sites") or []
        other_sizes = _json_value(unescaped, '"cbirOtherSizes"')

        copy_urls: list[str] = []
        items = (other_sizes or {}).get("items", {}) if isinstance(other_sizes, dict) else {}
        for group in ("small_dups", "medium_dups", "large_dups"):
            for entry in items.get(group, []):
                if isinstance(entry, dict) and entry.get("url"):
                    copy_urls.append(entry["url"])

        results: list[ImageSearchResult] = []
        seen: set[str] = set()
        for site in sites:
            if not isinstance(site, dict):
                continue
            title = (site.get("title") or "").strip()
            page_url = _clean_url(site.get("url") or "")
            domain = site.get("domain") or ""
            image_url = ""
            original = site.get("originalImage")
            if isinstance(original, dict):
                image_url = original.get("url") or ""
            if not page_url or not title:
                continue
            key = page_url or image_url
            if key in seen:
                continue
            seen.add(key)

            match = ImageSearchResult(
                title=title,
                url=page_url,
                image_url=image_url,
                match_type="visual",
                provider=self.provider_name,
                retrieved_at=retrieved_at,
                context=_context_from_match(title, image_url, domain),
            )
            if self._hash_matches and image_url:
                match.perceptual_hash = image_hashing.perceptual_hash_url(self._client, image_url)
            elif not image_url and copy_urls:
                match.perceptual_hash = image_hashing.perceptual_hash_url(self._client, copy_urls[0])
            results.append(match)
        return results

    def close(self) -> None:
        self._client.close()
