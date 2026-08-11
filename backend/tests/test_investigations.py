from fastapi.testclient import TestClient

from app.main import app
from tests.test_investigation_mapper import build_synthetic_run

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_investigation_returns_full_contract():
    response = client.post(
        "/api/investigations",
        json={
            "type": "text",
            "content": "This image shows today's earthquake in Vizag",
        },
    )
    assert response.status_code == 200
    body = response.json()

    assert body["id"] == "demo-vizag-earthquake"
    assert body["assessment"] == "MISLEADING_CONTEXT"
    assert body["assessmentLabel"] == "Misleading Context"
    assert body["claim"] == "This photograph shows today's earthquake in Vizag."
    assert body["entities"] == ["Vizag", "Earthquake", "Today"]
    assert body["originalSource"]["source"] == "Kyodo News"
    assert body["currentContext"]["location"] == "Vizag, India"

    assert len(body["changes"]) == 4
    assert body["changes"][0]["dimension"] == "Date"
    assert body["changes"][0]["type"] == "changed"

    assert len(body["trail"]) == 5
    assert body["trail"][0]["kind"] == "origin"

    assert body["sourceIndependence"]["posts"][-1]["name"] == "Kyodo News article"

    for group in ("primary", "supporting", "conflicting"):
        assert group in body["evidence"]
    assert body["evidence"]["primary"][0]["source"] == "Kyodo News"

    learning = body["learning"]
    assert "Reverse-image search" in learning["techniques"]
    assert learning["takeaway"]


def test_content_is_echoed_by_input_model():
    response = client.post(
        "/api/investigations",
        json={"type": "url", "content": "https://example.com/story"},
    )
    assert response.status_code == 200


def test_rejects_unknown_input_type():
    response = client.post(
        "/api/investigations",
        json={"type": "video", "content": "something"},
    )
    assert response.status_code == 422


def test_rejects_empty_content():
    response = client.post(
        "/api/investigations",
        json={"type": "text", "content": "   "},
    )
    assert response.status_code == 422


def test_real_mode_runs_pipeline_and_maps_response(monkeypatch):
    from app.config import settings
    from app.services import investigation_service

    monkeypatch.setattr(settings, "real_engine", True)
    run = build_synthetic_run()
    monkeypatch.setattr(
        investigation_service,
        "run_investigation",
        lambda raw, *, search, image_search: run,
    )

    response = client.post(
        "/api/investigations",
        json={"type": "text", "content": "This photo shows the rescue dog."},
    )
    assert response.status_code == 200
    body = response.json()

    assert body["id"].startswith("inv-")
    assert body["assessment"] == "NO_VERDICT"
    assert body["assessmentLabel"] == "Context investigation complete"
    assert body["claim"] == run.structured_claim.claim
    assert body["entities"] == run.structured_claim.entities
    assert body["originalSource"]["source"] == "Reuters Pictures"
    assert body["currentContext"]["location"] == "Turkey"
    assert body["changes"][0]["dimension"] == "Event"
    assert body["trail"][0]["kind"] == "origin"
    assert body["trail"][-1]["kind"] == "viral"
    assert body["evidence"]["primary"][0]["url"] == run.phase_d.trail.nodes[1].url
    assert body["learning"]["techniques"]
    assert "NO_VERDICT" in body["summary"] or "no verdict" in body["summary"].lower()


def test_mock_mode_still_returns_demo_when_real_engine_off(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "real_engine", False)
    response = client.post(
        "/api/investigations",
        json={"type": "text", "content": "This photo shows the rescue dog."},
    )
    assert response.status_code == 200
    assert response.json()["id"] == "demo-vizag-earthquake"
