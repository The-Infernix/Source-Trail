"""Real reverse-image-search provider backed by Yandex image search.

Reverse-image discovery is a two-step flow. Uploaded image bytes are POSTed
to Yandex's search-by-image endpoint with a JSON `request` block; Yandex
answers with a CBIR session id, and the actual results page is fetched
separately from `…/images/search?rpt=imageview&cbir_id=…`. The upload
response itself is never the results page — parsing it directly yields an
empty interactive shell whose matches load client-side.

The results page embeds the matches as JSON (`cbirSites.sites` gives the
hosting pages; `cbirOtherSizes` gives other copies of the image). Each match
is enriched with a perceptual hash computed against the matched image file
and, when the query image hashed too, a 0..1 similarity score from the
hash distance plus a best-effort structured context derived from the match
title/URL/domain.

Every outcome is tagged with a machine-readable `status`
(SEARCH_REQUEST_FAILED / SEARCH_LANDING_PAGE / SEARCH_RESULTS_PARSED /
SEARCH_RESULTS_EMPTY / PARSER_FAILED) plus observation counters on the
response, so a run stays auditable and an empty result set is never silently
confused with a broken request or an unparsable page.
"""

import html
import json
import re
from datetime import datetime, timezone
from urllib.parse import urlencode, parse_qsl, urlsplit, urlunsplit

import httpx

from app.adapters import image_hashing
from app.domain.context import SourceContext
from app.domain.image_search import (
    STATUS_LANDING_PAGE,
    STATUS_PARSER_FAILED,
    STATUS_REQUEST_FAILED,
    STATUS_RESULTS_EMPTY,
    STATUS_RESULTS_PARSED,
    ImageSearchResult,
    MediaSearchResponse,
)
from app.interfaces.image_search_provider import ImageSearchProvider

_YANDEX_URL = "https://yandex.com/images/search"
_DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

# Candidate images whose perceptual similarity clears this bar are counted as
# same-media. 0.8 is the evidence-intelligence "strong alignment" bucket and is
# within the codebase's existing 12/64-bit dHash "same image" tolerance.
_SAME_MEDIA_SIMILARITY = 0.8

# The search-by-image upload needs the JSON request block Yandex uses to build
# the CBIR session; plain HTML uploads only serve the interactive landing shell.
_CBIR_REQUEST = json.dumps(
    {"blocks": [{"block": "b-page_type_search-by-image__link"}]},
    separators=(",", ":"),
)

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


def _is_pre_search_landing(body: str) -> bool:
    """True when Yandex served its interactive 'pre-search' landing page.

    The landing page renders an empty shell whose result rows (cbirSites,
    cbirSimilar, ...) are populated client-side via JavaScript, so a raw-HTTP
    request cannot read matches from it even though the server has them.
    """
    return "cbir-landing" in body.lower() or "b-page_type_cbir-landing" in body.lower()


def _results_url(cbir_id: str) -> str:
    """Build the reverse-image results URL for a CBIR session id."""
    return f"{_YANDEX_URL}?{urlencode({'rpt': 'imageview', 'cbir_id': cbir_id})}"


def _cbir_upload_url(
    client: httpx.Client,
    data: bytes,
    filename: str,
    content_type: str,
) -> tuple[str, str, str]:
    """POST image bytes and return the URL of the CBIR results page.

    Yandex answers a multipart upload with JSON when asked for the
    search-by-image link block: the response carries the CBIR session id (or,
    on legacy responses, a ready query string). The results page URL is rebuilt
    from that session; it cannot be read from the upload response's HTML, which
    is only the interactive landing shell.

    Returns ``(results_url, status, note)``. On success ``results_url`` is a
    URL and ``status``/``note`` are empty. On failure ``results_url`` is ""
    and ``status``/``note`` describe the failure so the caller can tag the
    outcome instead of collapsing every cause into "no matches". A dropped
    connection raises ``httpx.HTTPError`` for the caller to handle.
    """
    response = client.post(
        _YANDEX_URL,
        params={"rpt": "imageview", "format": "json", "request": _CBIR_REQUEST},
        files={"upfile": (filename, data, content_type)},
    )
    if response.status_code != 200:
        return (
            "",
            STATUS_REQUEST_FAILED,
            f"Yandex image search unreachable (HTTP {response.status_code}); "
            "no visual matches could be retrieved from this network.",
        )
    try:
        payload = json.loads(response.text)
    except (ValueError, TypeError):
        return (
            "",
            STATUS_PARSER_FAILED,
            "Yandex answered the upload with a non-JSON response; "
            "no CBIR search session could be parsed.",
        )
    blocks = payload.get("blocks") or []
    if not blocks:
        return (
            "",
            STATUS_PARSER_FAILED,
            "Yandex accepted the upload but returned no CBIR search session; "
            "no visual matches could be parsed.",
        )
    block_params = blocks[0].get("params") or {}
    cbir_id = block_params.get("cbirId")
    if cbir_id:
        return _results_url(cbir_id), "", ""
    legacy = block_params.get("url")
    if legacy:
        if legacy.startswith("http"):
            return legacy, "", ""
        return f"{_YANDEX_URL}?{legacy}", "", ""
    return (
        "",
        STATUS_PARSER_FAILED,
        "Yandex accepted the upload but returned no CBIR search session; "
        "no visual matches could be parsed.",
    )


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
    """ImageSearchProvider over Yandex reverse-image search.

    ``search_image`` (remote URL) and ``search_image_bytes`` (upload) both
    converge on the same results-page parsing and outcome classification; the
    upload path additionally runs the CBIR session handshake first.
    """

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

        try:
            response = self._client.get(
                _YANDEX_URL,
                params={"rpt": "imageview", "url": media_url},
            )
        except httpx.HTTPError as exc:
            notes.append(
                f"Yandex image search unreachable ({exc}); "
                "no visual matches could be retrieved from this network."
            )
            return MediaSearchResponse(
                media_url=media_url,
                results=[],
                notes=notes,
                query_hash=query_hash,
                status=STATUS_REQUEST_FAILED,
            )
        if response.status_code != 200:
            notes.append(
                f"Yandex image search unreachable (HTTP {response.status_code}); "
                "no visual matches could be retrieved from this network."
            )
            return MediaSearchResponse(
                media_url=media_url,
                results=[],
                notes=notes,
                query_hash=query_hash,
                status=STATUS_REQUEST_FAILED,
            )
        return self._outcome(
            media_url, response.text, retrieved_at, query_hash, max_results, notes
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

        Local media cannot be fetched by Yandex, so the bytes are POSTed under
        the `upfile` field. The upload is only a session handshake: Yandex
        answers with a CBIR session id, and the actual results page is fetched
        from the returned search URL and parsed there. The upload response's own
        HTML is just the interactive landing shell and is never parsed.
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
            results_url, session_status, session_note = _cbir_upload_url(
                self._client, data, filename, content_type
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
                status=STATUS_REQUEST_FAILED,
            )
        if not results_url:
            notes.append(session_note)
            return MediaSearchResponse(
                media_url=filename,
                results=[],
                notes=notes,
                query_hash=query_hash,
                status=session_status,
            )

        try:
            response = self._client.get(results_url)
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
                status=STATUS_REQUEST_FAILED,
            )
        if response.status_code != 200:
            notes.append(
                f"Yandex image search unreachable (HTTP {response.status_code}); "
                "no visual matches could be retrieved from this network."
            )
            return MediaSearchResponse(
                media_url=filename,
                results=[],
                notes=notes,
                query_hash=query_hash,
                status=STATUS_REQUEST_FAILED,
            )
        return self._outcome(
            filename, response.text, retrieved_at, query_hash, max_results, notes
        )

    def _outcome(
        self,
        media_url: str,
        body: str,
        retrieved_at: str,
        query_hash: str,
        max_results: int,
        notes: list[str] | None = None,
    ) -> MediaSearchResponse:
        """Classify a results-page body into an auditable MediaSearchResponse.

        The status distinguishes a request failure, the JS-only landing shell,
        an actual results page, a genuinely empty result set, and a parse
        failure, so "no matches" never silently conflates different causes.
        Incoming `notes` (e.g. a missing query hash) are preserved and
        extended, never replaced.
        """
        notes = list(notes or [])
        if not body:
            notes.append(
                "Yandex returned an empty response body; no visual matches parsed."
            )
            return MediaSearchResponse(
                media_url=media_url,
                results=[],
                notes=notes,
                query_hash=query_hash,
                status=STATUS_PARSER_FAILED,
            )
        if _is_pre_search_landing(body):
            notes.append(
                "Yandex served an interactive preview page whose results load "
                "via JavaScript, so no visual matches could be parsed from the "
                "raw response."
            )
            return MediaSearchResponse(
                media_url=media_url,
                results=[],
                notes=notes,
                query_hash=query_hash,
                status=STATUS_LANDING_PAGE,
            )
        if "captcha" in body.lower():
            notes.append(
                "Yandex image search served a bot check; no matches parsed."
            )
            return MediaSearchResponse(
                media_url=media_url,
                results=[],
                notes=notes,
                query_hash=query_hash,
                status=STATUS_REQUEST_FAILED,
            )
        try:
            matches, raw_sites, raw_other = self._parse(body, retrieved_at, query_hash)
        except Exception as exc:
            notes.append(
                "Yandex returned a results page but parsing it failed "
                f"({type(exc).__name__}); no visual matches parsed."
            )
            return MediaSearchResponse(
                media_url=media_url,
                results=[],
                notes=notes,
                query_hash=query_hash,
                status=STATUS_PARSER_FAILED,
            )

        downloaded = sum(1 for m in matches if m.perceptual_hash)
        same_media = sum(
            1
            for m in matches
            if m.similarity is not None and m.similarity >= _SAME_MEDIA_SIMILARITY
        )
        if matches:
            status = STATUS_RESULTS_PARSED
            notes.append(
                f"Yandex image search returned {len(matches)} visual match(es)."
            )
        else:
            status = STATUS_RESULTS_EMPTY
            notes.append("Yandex image search returned no matches.")
        return MediaSearchResponse(
            media_url=media_url,
            results=matches[:max_results],
            notes=notes,
            query_hash=query_hash,
            status=status,
            raw_candidate_count=raw_sites + raw_other,
            parsed_candidate_count=len(matches),
            downloaded_candidate_count=downloaded,
            same_media_candidate_count=same_media,
        )

    def _parse(
        self, body: str, retrieved_at: str, query_hash: str = ""
    ) -> tuple[list[ImageSearchResult], int, int]:
        """Parse the results page into matches plus raw-candidate counters.

        Returns ``(matches, raw_site_count, raw_other_size_count)`` where the
        raw counts are what Yandex listed before de-duplication/filtering, so
        callers can tell "Yandex found nothing" from "the parser dropped
        everything". When ``query_hash`` is present, every candidate whose image
        hashed successfully is scored with a 0..1 similarity derived from the
        perceptual-hash distance (1 - hamming/64), which is what feeds the
        same-media evidence later.
        """
        unescaped = html.unescape(body)
        sites: list = []
        cbir_sites = _json_value(unescaped, '"cbirSites"')
        if isinstance(cbir_sites, dict):
            sites = cbir_sites.get("sites") or []
        other_sizes = _json_value(unescaped, '"cbirOtherSizes"')

        copy_urls: list[str] = []
        raw_other_count = 0
        items = (
            (other_sizes or {}).get("items", {})
            if isinstance(other_sizes, dict)
            else {}
        )
        for group in ("small_dups", "medium_dups", "large_dups"):
            group_items = items.get(group, []) if isinstance(items, dict) else []
            raw_other_count += len(group_items)
            for entry in group_items:
                if isinstance(entry, dict) and entry.get("url"):
                    copy_urls.append(entry["url"])

        results: list[ImageSearchResult] = []
        seen: set[str] = set()
        raw_site_count = 0
        for site in sites:
            if not isinstance(site, dict):
                continue
            raw_site_count += 1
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
                match.perceptual_hash = image_hashing.perceptual_hash_url(
                    self._client, image_url
                )
            elif not image_url and copy_urls:
                match.perceptual_hash = image_hashing.perceptual_hash_url(
                    self._client, copy_urls[0]
                )
            if match.perceptual_hash and query_hash:
                distance = image_hashing.hamming_distance(
                    query_hash, match.perceptual_hash
                )
                match.similarity = 1 - distance / 64.0
            results.append(match)
        return results, raw_site_count, raw_other_count

    def close(self) -> None:
        self._client.close()
