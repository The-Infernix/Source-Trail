"""Tests for the Gemini vision claim extractor and its rule-based fallback.

The AI path must be strictly additive: without a key, without image bytes, or
when the model call fails, the pipeline falls back to the deterministic
extractor — never a hard error, never a network call when it cannot help.
"""

import json

import httpx
import pytest

from app.services import ai_claim_extractor
from app.services.ai_claim_extractor import extract_claim_with_ai
from app.services.input_service import NormalizedInput


@pytest.fixture(autouse=True)
def _reset_vision_provider(monkeypatch):
    """Pin the vision provider to gemini so .env (VISION_PROVIDER=ollama)
    never leaks into these tests; Ollama tests override it explicitly."""
    monkeypatch.setattr(ai_claim_extractor.settings, "vision_provider", "gemini")


def _screenshot_input() -> NormalizedInput:
    return NormalizedInput(
        type="screenshot",
        content="/uploads/abc.jpg",
        media_bytes=b"\xff\xd8\xff\xe0 fake jpeg bytes",
        metadata={"local_filename": "abc.jpg"},
    )


def test_no_api_key_falls_back_to_rule_based(monkeypatch):
    monkeypatch.setattr(ai_claim_extractor.settings, "gemini_api_key", "")
    outcome = extract_claim_with_ai(_screenshot_input())
    assert outcome.provider == "rule-based"
    assert outcome.suggested_queries == []
    assert outcome.claim.claim


def test_no_text_image_upload_never_searches_the_upload_url(monkeypatch):
    monkeypatch.setattr(ai_claim_extractor.settings, "gemini_api_key", "")
    outcome = extract_claim_with_ai(_screenshot_input())
    assert outcome.claim.searchable is False
    assert "/uploads/" not in outcome.claim.claim
    assert "no readable text" in outcome.claim.claim
    assert outcome.claim.claim_type == "unclear"
    assert outcome.claim.entities == []


def test_image_upload_with_caption_stays_searchable(monkeypatch):
    monkeypatch.setattr(ai_claim_extractor.settings, "gemini_api_key", "")
    normalized = NormalizedInput(
        type="screenshot",
        content="/uploads/abc.jpg",
        extracted_text="This photo shows the Oso mudslide rescue.",
        media_bytes=b"\xff\xd8\xff\xe0 fake jpeg bytes",
        metadata={"local_filename": "abc.jpg"},
    )
    outcome = extract_claim_with_ai(normalized)
    assert outcome.provider == "rule-based"
    assert outcome.claim.searchable is True
    assert "mudslide" in outcome.claim.claim


def test_gemini_claims_stay_searchable(monkeypatch):
    monkeypatch.setattr(ai_claim_extractor.settings, "gemini_api_key", "test-key")
    payload = {
        "claim": "This photograph shows today's earthquake in Vizag.",
        "entities": ["Vizag"],
        "location": "Vizag",
        "event": "earthquake",
        "temporal_reference": "2026-08-10",
        "claim_type": "event_attribution",
        "suggested_queries": ["Vizag earthquake photo"],
    }
    fake = _FakeClient(json.dumps(payload))
    monkeypatch.setattr(
        ai_claim_extractor.httpx, "Client", lambda **kwargs: fake
    )
    outcome = extract_claim_with_ai(_screenshot_input())
    assert outcome.provider == "gemini"
    assert outcome.claim.searchable is True


def test_text_input_never_calls_the_network(monkeypatch):
    monkeypatch.setattr(ai_claim_extractor.settings, "gemini_api_key", "test-key")

    def _forbid(*args, **kwargs):
        raise AssertionError("network must not be touched for text input")

    monkeypatch.setattr(ai_claim_extractor.httpx, "Client", _forbid)
    normalized = NormalizedInput(
        type="text",
        content="This photo shows the rescue dog after the Oso mudslide.",
    )
    outcome = extract_claim_with_ai(normalized)
    assert outcome.provider == "rule-based"
    assert "mudslide" in outcome.claim.claim


def test_failed_gemini_call_falls_back_to_rule_based(monkeypatch):
    monkeypatch.setattr(ai_claim_extractor.settings, "gemini_api_key", "test-key")
    monkeypatch.setattr(
        ai_claim_extractor,
        "_extract_via_gemini",
        lambda normalized: (_ for _ in ()).throw(RuntimeError("model down")),
    )
    outcome = extract_claim_with_ai(_screenshot_input())
    assert outcome.provider == "rule-based"
    assert outcome.suggested_queries == []


class _FakeResponse:
    def __init__(self, text: str) -> None:
        self._text = text

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {"candidates": [{"content": {"parts": [{"text": self._text}]}}]}


class _FakeClient:
    def __init__(self, text: str) -> None:
        self._text = text
        self.sent: dict | None = None

    def __enter__(self) -> "_FakeClient":
        return self

    def __exit__(self, *args) -> None:
        return None

    def post(self, url: str, *, params: dict, json: dict) -> _FakeResponse:
        self.sent = {"url": url, "params": params, "json": json}
        return _FakeResponse(self._text)


def test_gemini_extraction_builds_claim_and_queries(monkeypatch):
    monkeypatch.setattr(ai_claim_extractor.settings, "gemini_api_key", "test-key")
    payload = {
        "claim": "This photograph shows today's earthquake in Vizag.",
        "entities": ["Vizag", "Earthquake"],
        "location": "Vizag",
        "event": "earthquake",
        "temporal_reference": "2026-08-10",
        "claim_type": "event_attribution",
        "suggested_queries": [
            "Vizag earthquake August 2026 photo",
            "earthquake Vizag 10 August 2026",
        ],
    }
    fake = _FakeClient("```json\n" + json.dumps(payload) + "\n```")
    monkeypatch.setattr(
        ai_claim_extractor.httpx, "Client", lambda **kwargs: fake
    )

    outcome = extract_claim_with_ai(_screenshot_input())

    assert outcome.provider == "gemini"
    assert outcome.claim.claim == payload["claim"]
    assert outcome.claim.location == "Vizag"
    assert outcome.claim.claim_type == "event_attribution"
    assert outcome.suggested_queries == payload["suggested_queries"]
    assert "test-key" in fake.sent["params"]["key"]
    sent_json = fake.sent["json"]
    inline = sent_json["contents"][0]["parts"][0]["inline_data"]
    assert inline["mime_type"] == "image/jpeg"


def test_gemini_junk_response_falls_back_to_rule_based(monkeypatch):
    monkeypatch.setattr(ai_claim_extractor.settings, "gemini_api_key", "test-key")
    fake = _FakeClient("this is not json")
    monkeypatch.setattr(
        ai_claim_extractor.httpx, "Client", lambda **kwargs: fake
    )
    outcome = extract_claim_with_ai(_screenshot_input())
    assert outcome.provider == "rule-based"


def test_invalid_claim_type_falls_back_to_rule_based(monkeypatch):
    monkeypatch.setattr(ai_claim_extractor.settings, "gemini_api_key", "test-key")
    payload = {
        "claim": "Something happened.",
        "entities": [],
        "location": None,
        "event": None,
        "temporal_reference": None,
        "claim_type": "not-a-valid-type",
        "suggested_queries": [],
    }
    fake = _FakeClient(json.dumps(payload))
    monkeypatch.setattr(
        ai_claim_extractor.httpx, "Client", lambda **kwargs: fake
    )
    outcome = extract_claim_with_ai(_screenshot_input())
    assert outcome.provider == "rule-based"


def test_vision_provider_none_never_calls_the_network(monkeypatch):
    monkeypatch.setattr(ai_claim_extractor.settings, "vision_provider", "none")
    monkeypatch.setattr(ai_claim_extractor.settings, "gemini_api_key", "test-key")

    def _forbid(*args, **kwargs):
        raise AssertionError("network must not be touched when provider is none")

    monkeypatch.setattr(ai_claim_extractor.httpx, "Client", _forbid)
    outcome = extract_claim_with_ai(_screenshot_input())
    assert outcome.provider == "rule-based"


class _OllamaFakeResponse:
    def __init__(self, content: str, status: int = 200) -> None:
        self._content = content
        self.status = status

    def raise_for_status(self) -> None:
        if self.status >= 400:
            raise httpx.HTTPStatusError(
                "ollama error", request=None, response=None
            )

    def json(self) -> dict:
        return {"message": {"content": self._content}}


class _OllamaFakeClient:
    def __init__(self, content: str, status: int = 200) -> None:
        self._content = content
        self.status = status
        self.sent: dict | None = None

    def __enter__(self) -> "_OllamaFakeClient":
        return self

    def __exit__(self, *args) -> None:
        return None

    def post(self, url: str, *, json: dict) -> _OllamaFakeResponse:
        self.sent = {"url": url, "json": json}
        return _OllamaFakeResponse(self._content, self.status)


def test_ollama_extraction_builds_claim_and_queries(monkeypatch):
    monkeypatch.setattr(ai_claim_extractor.settings, "vision_provider", "ollama")
    monkeypatch.setattr(ai_claim_extractor.settings, "gemini_api_key", "")
    payload = {
        "claim": "This photograph shows today's earthquake in Vizag.",
        "entities": ["Vizag"],
        "location": "Vizag",
        "event": "earthquake",
        "temporal_reference": "2026-08-10",
        "claim_type": "event_attribution",
        "suggested_queries": ["Vizag earthquake photo August 2026"],
    }
    fake = _OllamaFakeClient(json.dumps(payload))
    monkeypatch.setattr(
        ai_claim_extractor.httpx, "Client", lambda **kwargs: fake
    )

    outcome = extract_claim_with_ai(_screenshot_input())

    assert outcome.provider == "ollama"
    assert outcome.claim.claim == payload["claim"]
    assert outcome.claim.location == "Vizag"
    assert outcome.claim.claim_type == "event_attribution"
    assert outcome.claim.searchable is True
    assert outcome.suggested_queries == payload["suggested_queries"]

    sent_url = fake.sent["url"]
    sent_json = fake.sent["json"]
    assert sent_url == "http://localhost:11434/api/chat"
    assert sent_json["model"] == ai_claim_extractor.settings.ollama_model
    assert sent_json["stream"] is False
    assert sent_json["format"] == "json"
    image_part = sent_json["messages"][1]["images"][0]
    assert image_part.startswith("/9j/")  # base64 of the fake JPEG bytes


def test_ollama_server_down_falls_back_to_rule_based(monkeypatch):
    monkeypatch.setattr(ai_claim_extractor.settings, "vision_provider", "ollama")
    monkeypatch.setattr(ai_claim_extractor.settings, "gemini_api_key", "")

    def _down(*args, **kwargs):
        raise httpx.ConnectError("connection refused", request=None)

    monkeypatch.setattr(ai_claim_extractor.httpx, "Client", _down)
    outcome = extract_claim_with_ai(_screenshot_input())
    assert outcome.provider == "rule-based"
    assert outcome.suggested_queries == []


def test_ollama_junk_response_falls_back_to_rule_based(monkeypatch):
    monkeypatch.setattr(ai_claim_extractor.settings, "vision_provider", "ollama")
    monkeypatch.setattr(ai_claim_extractor.settings, "gemini_api_key", "")
    fake = _OllamaFakeClient("this is not json")
    monkeypatch.setattr(
        ai_claim_extractor.httpx, "Client", lambda **kwargs: fake
    )
    outcome = extract_claim_with_ai(_screenshot_input())
    assert outcome.provider == "rule-based"


def test_ollama_http_error_falls_back_to_rule_based(monkeypatch):
    monkeypatch.setattr(ai_claim_extractor.settings, "vision_provider", "ollama")
    monkeypatch.setattr(ai_claim_extractor.settings, "gemini_api_key", "")
    fake = _OllamaFakeClient("model not found", status=404)
    monkeypatch.setattr(
        ai_claim_extractor.httpx, "Client", lambda **kwargs: fake
    )
    outcome = extract_claim_with_ai(_screenshot_input())
    assert outcome.provider == "rule-based"


def test_extract_json_payload_handles_fenced_and_prose_wrapped_json():
    extract = ai_claim_extractor._extract_json_payload

    assert extract('{"claim": "a"}') == {"claim": "a"}
    assert extract('```json\n{"claim": "a"}\n```') == {"claim": "a"}
    assert extract('Here you go: {"claim": "a"} hope that helps') == {
        "claim": "a"
    }

    with pytest.raises(ValueError):
        extract("no json here at all")
