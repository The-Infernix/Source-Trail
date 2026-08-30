"""Tests for URL fetching, media uploads and request validation.

URL fetch tests run against a real local HTTP server so the stdlib urllib
path is exercised end to end. Upload tests exercise the multipart endpoint
and the static file mount back.
"""

from __future__ import annotations

import io
import os
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient
from PIL import Image

# Point uploads at a throwaway directory BEFORE importing the app so the
# static mount and the save path agree, regardless of import order.
_TEST_UPLOAD_DIR = tempfile.mkdtemp(prefix="sourcetrail-test-uploads-")
os.environ["UPLOAD_DIR"] = _TEST_UPLOAD_DIR

from app.adapters.url_fetcher import UrlFetchError, fetch_url  # noqa: E402
from app.main import app  # noqa: E402
from tests.test_investigation_mapper import build_synthetic_run  # noqa: E402

client = TestClient(app)


# --------------------------------------------------------------------------
# URL fetching (stdlib urllib against a real local HTTP server)
# --------------------------------------------------------------------------

_SAMPLE_PAGE = b"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>Example Story Title</title>
  <meta name="description" content="The meta description of the story.">
  <meta property="og:title" content="OG title (ignored; title wins)">
  <script>var secret = "never in text";</script>
  <style>.hidden { color: red; }</style>
</head>
<body>
  <p>First paragraph with real content.</p>
  <p>Second paragraph  about  the  story.</p>
</body>
</html>"""


class _Handler(BaseHTTPRequestHandler):
    page: bytes = b""
    status: int = 200

    def do_GET(self) -> None:
        self.send_response(self.status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(self.page)))
        self.end_headers()
        self.wfile.write(self.page)

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        pass


@pytest.fixture
def html_server():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    _Handler.status = 200
    _Handler.page = b""
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()


def _page_url(server: ThreadingHTTPServer, path: str = "/story") -> str:
    return f"http://127.0.0.1:{server.server_port}{path}"


def test_fetch_url_extracts_title_description_and_text(html_server):
    _Handler.page = _SAMPLE_PAGE
    content = fetch_url(_page_url(html_server))
    assert content.title == "Example Story Title"
    assert content.description == "The meta description of the story."
    assert "First paragraph with real content." in content.text
    assert "Second paragraph" in content.text


def test_fetch_url_excludes_script_and_style(html_server):
    _Handler.page = _SAMPLE_PAGE
    content = fetch_url(_page_url(html_server))
    assert "never in text" not in content.text
    assert ".hidden" not in content.text


def test_fetch_url_snippet_prefers_title_then_description(html_server):
    _Handler.page = _SAMPLE_PAGE
    content = fetch_url(_page_url(html_server))
    assert content.snippet().startswith("Example Story Title")
    assert "The meta description" in content.snippet()
    assert "First paragraph" in content.snippet()


def test_fetch_url_rejects_non_http_scheme():
    with pytest.raises(UrlFetchError):
        fetch_url("file:///etc/passwd")
    with pytest.raises(UrlFetchError):
        fetch_url("ftp://example.com/file")


def test_fetch_url_rejects_malformed_url():
    with pytest.raises(UrlFetchError):
        fetch_url("not a url at all")


def test_fetch_url_raises_on_http_error(html_server):
    _Handler.status = 404
    _Handler.page = b"<html>not found</html>"
    with pytest.raises(UrlFetchError, match="404"):
        fetch_url(_page_url(html_server))


def test_fetch_url_raises_on_oversized_response(html_server):
    _Handler.page = b"<html><body>" + b"x" * 4096 + b"</body></html>"
    with pytest.raises(UrlFetchError, match="exceeds"):
        fetch_url(_page_url(html_server), max_bytes=1024)


# --------------------------------------------------------------------------
# URL input -> real claim (wiring into create_investigation)
# --------------------------------------------------------------------------

def test_url_input_uses_fetched_page_as_claim(monkeypatch):
    from app.adapters.url_fetcher import UrlContent
    from app.services import investigation_service

    captured: dict = {}
    run = build_synthetic_run()

    def fake_fetch(url, *, timeout, max_bytes):
        captured["url"] = url
        return UrlContent(
            url=url,
            title="Example Story Title",
            description="The meta description.",
            text="Body text about the story.",
        )

    monkeypatch.setattr(investigation_service, "fetch_url", fake_fetch)

    def fake_run(raw, *, search, image_search, parallel=True):
        captured["raw"] = raw
        return run

    monkeypatch.setattr(investigation_service, "run_investigation", fake_run)

    response = client.post(
        "/api/investigations",
        json={"type": "url", "content": "https://example.com/story"},
    )
    assert response.status_code == 200
    assert captured["url"] == "https://example.com/story"
    assert captured["raw"].extracted_text == (
        "Example Story Title The meta description. Body text about the story."
    )


def test_url_input_falls_back_to_bare_url_when_fetch_fails(monkeypatch):
    from app.services import investigation_service

    captured: dict = {}
    run = build_synthetic_run()

    monkeypatch.setattr(
        investigation_service,
        "fetch_url",
        lambda url, *, timeout, max_bytes: (_ for _ in ()).throw(
            UrlFetchError("boom")
        ),
    )

    def fake_run(raw, *, search, image_search, parallel=True):
        captured["raw"] = raw
        return run

    monkeypatch.setattr(investigation_service, "run_investigation", fake_run)

    response = client.post(
        "/api/investigations",
        json={"type": "url", "content": "https://example.com/dead"},
    )
    assert response.status_code == 200
    assert captured["raw"].extracted_text is None


# --------------------------------------------------------------------------
# Media uploads (multipart endpoint + static serving + hashing)
# --------------------------------------------------------------------------

def _png_bytes(size: int = 8) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (size, size), (255, 0, 0)).save(buffer, format="PNG")
    return buffer.getvalue()


def _point_uploads_at(tmp_path, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "upload_dir", str(tmp_path))
    for route in app.routes:
        if getattr(route, "path", None) == "/uploads":
            route.app.directory = str(tmp_path)
            route.app.all_directories = [str(tmp_path)]


def test_upload_saves_and_serves_media(tmp_path, monkeypatch):
    _point_uploads_at(tmp_path, monkeypatch)
    data = _png_bytes()

    response = client.post(
        "/api/uploads",
        files={"file": ("shot.png", data, "image/png")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["size"] == len(data)
    assert body["content_type"] == "image/png"
    assert body["url"].startswith("/uploads/")
    assert body["url"].endswith(".png")
    assert len(body["sha256"]) == 64
    assert len(body["perceptual_hash"]) == 16

    served = client.get(body["url"])
    assert served.status_code == 200
    assert served.content == data


def test_upload_rejects_non_image(tmp_path, monkeypatch):
    _point_uploads_at(tmp_path, monkeypatch)
    response = client.post(
        "/api/uploads",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 415


def test_upload_rejects_empty_file(tmp_path, monkeypatch):
    _point_uploads_at(tmp_path, monkeypatch)
    response = client.post(
        "/api/uploads",
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert response.status_code == 400


def test_upload_enforces_size_limit(tmp_path, monkeypatch):
    from app.config import settings

    _point_uploads_at(tmp_path, monkeypatch)
    monkeypatch.setattr(settings, "max_upload_mb", 0)
    response = client.post(
        "/api/uploads",
        files={"file": ("big.png", _png_bytes(), "image/png")},
    )
    assert response.status_code == 413


def test_local_upload_resolves_to_bytes_for_image_search(tmp_path, monkeypatch):
    from app.services import investigation_service

    _point_uploads_at(tmp_path, monkeypatch)
    data = _png_bytes()
    upload = client.post(
        "/api/uploads",
        files={"file": ("shot.png", data, "image/png")},
    )
    assert upload.status_code == 200
    url = upload.json()["url"]

    resolved = investigation_service._resolve_local_media(url)
    assert resolved is not None
    saved_bytes, filename = resolved
    assert saved_bytes == data
    assert filename == url.rsplit("/", 1)[-1]

    # A path-traversal lookalike and a foreign URL resolve to nothing.
    assert investigation_service._resolve_local_media("/uploads/../../etc/passwd") is None
    assert investigation_service._resolve_local_media("https://example.com/x.png") is None


# --------------------------------------------------------------------------
# Request validation (422 handling)
# --------------------------------------------------------------------------

def test_rejects_missing_content():
    response = client.post("/api/investigations", json={"type": "text"})
    assert response.status_code == 422


def test_rejects_non_string_content():
    response = client.post(
        "/api/investigations",
        json={"type": "text", "content": 12345},
    )
    assert response.status_code == 422


def test_rejects_content_longer_than_10000_chars():
    response = client.post(
        "/api/investigations",
        json={"type": "text", "content": "x" * 10_001},
    )
    assert response.status_code == 422


def test_rejects_text_longer_than_10000_chars():
    response = client.post(
        "/api/investigations",
        json={"type": "image", "content": "https://example.com/p.png", "text": "y" * 10_001},
    )
    assert response.status_code == 422
