import html

from app.adapters.real_image_search_provider import (
    _clean_url,
    _context_from_match,
    _json_value,
    _parse_date,
)
from app.adapters.real_search_provider import _infer_role, _target_url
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
