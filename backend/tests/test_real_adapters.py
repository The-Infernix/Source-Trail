import html
import io
import json

import httpx

from PIL import Image

from app.adapters.real_image_search_provider import (
    RealImageSearchProvider,
    STATUS_LANDING_PAGE,
    STATUS_PARSER_FAILED,
    STATUS_REQUEST_FAILED,
    STATUS_RESULTS_EMPTY,
    STATUS_RESULTS_PARSED,
    _cbir_upload_url,
    _clean_url,
    _context_from_match,
    _is_pre_search_landing,
    _json_value,
    _parse_date,
    _results_url,
)
from app.adapters.real_search_provider import (
    RealSearchProvider,
    _DDG_LITE_URL,
    _YAHOO_URL,
    _infer_role,
    _target_url,
)
from app.engine.real_run import _dedupe_image_candidates, _role_for_visual_match
from app.domain.image_search import ImageSearchResult
from app.domain.source import CandidateSource


def test_target_url_resolves_ddg_redirect():
    href = (
        "//duckduckgo.com/l/?uddg=https%3A%2F%2Fapnews.com%2Farticle%2Fx"
        "&amp;rut=abc"
    )
    assert _target_url(href) == "https://apnews.com/article/x"


def test_target_url_returns_empty_for_non_http():
    assert _target_url("javascript:void(0)") == ""


def test_infer_role_flags_factchecks_only():
    assert _infer_role("2014 photo misrepresented", "https://apnews.com/fact-check/x") == "factcheck"
    assert _infer_role("Old US image circulates", "https://factcheck.afp.com/123") == "factcheck"
    assert _infer_role("Rescue dog works 56 hours", "https://prismnews.com/x") is None


def test_parse_date_from_url_paths():
    assert _parse_date("https://i.dailymail.co.uk/i/pix/2014/04/01/x.jpg", "") == "2014-04-01"
    assert _parse_date("https://s.abcnews.com/images/US/AP_mudslide_140331_DG.jpg", "") == "2014-03-31"
    assert _parse_date("https://example.com/no-date.jpg", "") == ""


def test_context_from_match_derives_mudslide_context():
    ctx = _context_from_match(
        "Dog Tired Searchers Need Break From Washington Mudslide",
        "https://s.abcnews.com/images/US/AP_mudslide_140331_DG.jpg",
        "abcnews.com",
    )
    assert ctx is not None
    assert ctx.date == "2014-03-31"
    assert ctx.location == "Washington, United States"
    assert ctx.event == "mudslide"
    assert ctx.publisher == "ABC News"


def test_context_from_match_none_when_no_signals():
    assert (
        _context_from_match("Some unrelated blog", "https://example.com/x.jpg", "example.com")
        is None
    )


def test_clean_url_strips_tracking_params():
    url = "https://abcnews.com/x?id=1&utm_medium=organic&utm_source=yandexsmartcamera"
    cleaned = _clean_url(url)
    assert "utm_" not in cleaned
    assert cleaned.startswith("https://abcnews.com/x?id=1")


def test_json_value_extracts_html_escaped_json():
    body = html.unescape(
        'window.data = &quot;cbirSites&quot;:{"sites":[{"title":"A","url":"U"}]} more'
    )
    value = _json_value(body, '"cbirSites"')
    assert value == {"sites": [{"title": "A", "url": "U"}]}


def test_pre_search_landing_detected():
    assert _is_pre_search_landing("b-page_type_cbir-landing b-page_entry_pre-search")
    assert _is_pre_search_landing('"page":"cbir-landing"')
    assert not _is_pre_search_landing('<div>cbirSites results here</div>')


def test_role_for_visual_match_requires_dated_history():
    old = ImageSearchResult(
        url="https://abcnews.com/2014",
        context=_context_from_match(
            "Washington Mudslide", "https://s.abcnews.com/x/140331.jpg", "abcnews.com"
        ),
    )
    assert _role_for_visual_match(old, "2023-02-06") == "origin"
    undated = ImageSearchResult(url="https://x.example/2023", context=None)
    assert _role_for_visual_match(undated, "2023-02-06") is None


def test_dedupe_image_candidates_keeps_earliest_per_hash():
    def candidate(url, date, hash_):
        return CandidateSource(
            url=url,
            title="x",
            perceptual_hash=hash_,
            published=date,
            context=__import__("app.domain.context", fromlist=["SourceContext"]).SourceContext(
                date=date, event="mudslide", location="Washington"
            ),
        )

    later = candidate("https://dailymail.co.uk", "2014-04-01", "AAAA")
    earlier = candidate("https://abcnews.com", "2014-03-31", "AAAA")
    other = candidate("https://avax.news", None, "BBBB")
    kept = _dedupe_image_candidates([later, earlier, other])
    urls = {c.url for c in kept}
    assert "https://abcnews.com" in urls
    assert "https://dailymail.co.uk" not in urls
    assert "https://avax.news" in urls


def test_dedupe_prefers_context_rich_candidate_when_undated():
    from app.domain.context import SourceContext

    barren = CandidateSource(
        url="https://gettyimages.com/detail/481319913",
        title="News photo",
        perceptual_hash="AAAA",
        context=None,
    )
    rich = CandidateSource(
        url="https://gettyimages.com/photos/oso-landslide",
        title="Oso Landslide stock photos",
        perceptual_hash="AAAA",
        context=SourceContext(
            location="Oso, Washington, United States",
            event="landslide",
            caption="347 Oso Landslide Stock Photos",
        ),
    )
    kept = _dedupe_image_candidates([barren, rich])
    assert [c.url for c in kept] == ["https://gettyimages.com/photos/oso-landslide"]


class _FailingClient:
    """Every request dies with a network-level error (no HTTP response)."""

    def __init__(self, error: Exception) -> None:
        self._error = error

    def get(self, url: str, params: dict | None = None):
        raise self._error

    def close(self) -> None:
        pass


def test_search_provider_turns_network_failures_into_empty_notes():
    provider = RealSearchProvider(
        client=_FailingClient(httpx.ReadError("connection reset", request=None)),
        retries=0,
    )
    response = provider.search("rescue dog", max_results=5)
    assert response.results == []
    assert len(response.notes) == 2
    assert all("unreachable" in note for note in response.notes)


def test_search_provider_fails_over_to_yahoo_when_ddg_connection_drops():
    yahoo_html = """
    <ol>
      <li>
        <a href="https://r.search.yahoo.com/_ylt=A/RU=https%3A%2F%2Fabcnews.com%2Farticle%2Fx/RK=2">
          <h3 class="title">Rescue dog article</h3>
        </a>
      </li>
    </ol>
    """

    class _MixedClient:
        def __init__(self) -> None:
            self.calls: list[str] = []

        def get(self, url: str, params: dict | None = None):
            self.calls.append(url)
            if url == _DDG_LITE_URL:
                raise httpx.ConnectTimeout("timed out", request=None)

            class _Resp:
                status_code = 200
                text = yahoo_html

            return _Resp()

        def close(self) -> None:
            pass

    client = _MixedClient()
    provider = RealSearchProvider(client=client, retries=0)
    response = provider.search("rescue dog", max_results=5)

    assert client.calls == [_DDG_LITE_URL, _YAHOO_URL]
    assert len(response.results) == 1
    assert response.results[0].url == "https://abcnews.com/article/x"
    assert any("Fell back to Yahoo" in note for note in response.notes)


# --- Yandex reverse-image upload flow + observability -----------------------


# A results page whose embedded JSON matches what Yandex renders after the CBIR
# session: three cbirSites (one without a usable URL, so it must be filtered)
# and one cbirOtherSizes duplicate.
_CBIR_EMBEDDED = (
    '"cbirSites":{"sites":['
    '{"title":"Dog Tired Searchers Need Break From Washington Mudslide",'
    '"url":"https://abcnews.com/article/x?utm_source=yandexsmartcamera",'
    '"domain":"abcnews.com",'
    '"originalImage":{"url":"https://img.example.com/a.jpg"}},'
    '{"title":"Some undated blog",'
    '"url":"https://blog.example.com/p",'
    '"domain":"blog.example.com",'
    '"originalImage":{"url":"https://img.example.com/b.jpg"}},'
    '{"title":"missing url only"}'
    "]},"
    '"cbirOtherSizes":{"items":{"small_dups":'
    '[{"url":"https://img.example.com/c.jpg"}],'
    '"medium_dups":[],"large_dups":[]}}'
)
_RESULTS_BODY = (
    "<html><body><script>window.state={" + _CBIR_EMBEDDED + "}</script></body></html>"
)
_EMPTY_RESULTS_BODY = (
    '<html><body><script>window.state={"cbirSites":{"sites":[]},'
    '"cbirOtherSizes":{"items":{}}}</script></body></html>'
)
_LANDING_BODY = (
    '<html><body class="b-page_type_cbir-landing b-page_entry_pre-search">'
    "landing shell</body></html>"
)


class _FakeResponse:
    def __init__(self, status_code: int, text: str, content: bytes = b"") -> None:
        self.status_code = status_code
        self.text = text
        self.content = content or text.encode("utf-8")


class _UploadFlowClient:
    """POST answers the CBIR session handshake; GET serves the results page."""

    def __init__(self, session: dict, results_body: str | None = None) -> None:
        self._session = session
        self._results = results_body
        self.posts: list[tuple[str, dict, dict]] = []
        self.gets: list[tuple[str, dict | None]] = []

    def post(self, url: str, params: dict | None = None, files: dict | None = None):
        self.posts.append((url, params or {}, files or {}))
        return _FakeResponse(200, json.dumps(self._session))

    def get(self, url: str, params: dict | None = None):
        self.gets.append((url, params))
        if self._results is None:
            raise httpx.ReadError("connection reset", request=None)
        return _FakeResponse(200, self._results)

    def close(self) -> None:
        pass


def test_search_image_bytes_requests_cbir_session_then_parses_results():
    session = {"blocks": [{"params": {"cbirId": "1234/abcd"}}]}
    client = _UploadFlowClient(session, _RESULTS_BODY)
    provider = RealImageSearchProvider(client=client, hash_matches=False)

    response = provider.search_image_bytes(b"not an image")

    assert response.status == STATUS_RESULTS_PARSED
    assert len(response.results) == 2
    assert response.raw_candidate_count == 4
    assert response.parsed_candidate_count == 2
    assert response.downloaded_candidate_count == 0
    assert response.same_media_candidate_count == 0
    assert any("no query hash" in note for note in response.notes)

    # The upload must go through the JSON request block, never the plain-HTML
    # landing upload.
    assert client.posts
    url, params, files = client.posts[0]
    assert url == "https://yandex.com/images/search"
    assert params["format"] == "json"
    assert "b-page_type_search-by-image__link" in params["request"]
    assert "upfile" in files

    # Results are fetched from the CBIR session URL, not the upload page.
    fetched = [u for (u, _params) in client.gets]
    assert fetched == ["https://yandex.com/images/search?rpt=imageview&cbir_id=1234%2Fabcd"]


def test_search_image_bytes_marks_request_failed_when_upload_drops():
    class _BrokenPost:
        def post(self, url: str, params: dict | None = None, files: dict | None = None):
            raise httpx.ReadError("connection reset", request=None)

        def get(self, url: str, params: dict | None = None):
            raise AssertionError("must not GET after a failed upload")

        def close(self) -> None:
            pass

    provider = RealImageSearchProvider(client=_BrokenPost(), hash_matches=False)
    response = provider.search_image_bytes(b"not an image")

    assert response.status == STATUS_REQUEST_FAILED
    assert response.results == []
    assert any("unreachable" in note for note in response.notes)


def test_search_image_bytes_marks_request_failed_when_results_fetch_drops():
    session = {"blocks": [{"params": {"cbirId": "1234/abcd"}}]}
    client = _UploadFlowClient(session, results_body=None)
    provider = RealImageSearchProvider(client=client, hash_matches=False)

    response = provider.search_image_bytes(b"not an image")

    assert response.status == STATUS_REQUEST_FAILED
    assert response.results == []
    assert any("unreachable" in note for note in response.notes)


def test_search_image_bytes_marks_parser_failed_when_no_cbir_session():
    client = _UploadFlowClient({"blocks": [{"params": {}}]}, results_body=None)
    provider = RealImageSearchProvider(client=client, hash_matches=False)

    response = provider.search_image_bytes(b"not an image")

    assert response.status == STATUS_PARSER_FAILED
    assert response.results == []
    assert not client.gets, "must not fetch a results page without a session"
    assert any("no CBIR search session" in note for note in response.notes)


def test_search_image_bytes_marks_parser_failed_when_upload_is_not_json():
    class _TextPost:
        def post(self, url: str, params: dict | None = None, files: dict | None = None):
            return _FakeResponse(200, "<html>consent shell</html>")

        def get(self, url: str, params: dict | None = None):
            raise AssertionError("must not GET without a session")

        def close(self) -> None:
            pass

    provider = RealImageSearchProvider(client=_TextPost(), hash_matches=False)
    response = provider.search_image_bytes(b"not an image")

    assert response.status == STATUS_PARSER_FAILED
    assert any("non-JSON" in note for note in response.notes)


def test_search_image_bytes_marks_landing_when_results_page_is_js_shell():
    session = {"blocks": [{"params": {"cbirId": "1234/abcd"}}]}
    client = _UploadFlowClient(session, _LANDING_BODY)
    provider = RealImageSearchProvider(client=client, hash_matches=False)

    response = provider.search_image_bytes(b"not an image")

    assert response.status == STATUS_LANDING_PAGE
    assert response.results == []
    assert any("JavaScript" in note for note in response.notes)


def test_search_image_bytes_distinguishes_empty_results_from_failure():
    session = {"blocks": [{"params": {"cbirId": "1234/abcd"}}]}
    client = _UploadFlowClient(session, _EMPTY_RESULTS_BODY)
    provider = RealImageSearchProvider(client=client, hash_matches=False)

    response = provider.search_image_bytes(b"not an image")

    assert response.status == STATUS_RESULTS_EMPTY
    assert response.results == []
    assert response.raw_candidate_count == 0
    assert response.parsed_candidate_count == 0
    assert any("returned no matches" in note for note in response.notes)


def test_search_image_scores_same_media_from_perceptual_hash():
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), (120, 80, 40)).save(buf, format="PNG")
    png = buf.getvalue()

    class _HashClient:
        def __init__(self) -> None:
            self.gets: list[tuple[str, dict | None]] = []

        def get(self, url: str, params: dict | None = None):
            self.gets.append((url, params))
            if params is not None:
                return _FakeResponse(200, _RESULTS_BODY)
            return _FakeResponse(200, "", content=png)

        def close(self) -> None:
            pass

    client = _HashClient()
    provider = RealImageSearchProvider(client=client, hash_matches=True)
    response = provider.search_image("https://media.example.com/q.jpg")

    assert response.status == STATUS_RESULTS_PARSED
    assert response.query_hash
    assert len(response.results) == 2
    assert response.parsed_candidate_count == 2
    assert response.downloaded_candidate_count == 2
    assert response.same_media_candidate_count == 2
    for match in response.results:
        assert match.perceptual_hash
        assert match.similarity == 1.0, "identical pixels must hash to the same value"


def test_cbir_upload_url_accepts_legacy_query_string_session():
    class _LegacyClient:
        def post(self, url: str, params: dict | None = None, files: dict | None = None):
            return _FakeResponse(
                200, json.dumps({"blocks": [{"params": {"url": "rpt=imageview&cbir_id=9%2Fz"}}]})
            )

        def close(self) -> None:
            pass

    url, status, note = _cbir_upload_url(_LegacyClient(), b"x", "u.jpg", "image/jpeg")
    assert url == "https://yandex.com/images/search?rpt=imageview&cbir_id=9%2Fz"
    assert status == ""
    assert note == ""


def test_results_url_encodes_cbir_id():
    assert _results_url("1234/abcd") == (
        "https://yandex.com/images/search?rpt=imageview&cbir_id=1234%2Fabcd"
    )
