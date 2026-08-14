"""Tests for the Gemini vision claim extractor and its rule-based fallback.

The AI path must be strictly additive: without a key, without image bytes, or
when the model call fails, the pipeline falls back to the deterministic
extractor — never a hard error, never a network call when it cannot help.
"""

import json

from app.services import ai_claim_extractor
from app.services.ai_claim_extractor import extract_claim_with_ai
from app.services.input_service import NormalizedInput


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
