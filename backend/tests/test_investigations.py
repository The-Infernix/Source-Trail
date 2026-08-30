from fastapi.testclient import TestClient

from app.main import app
from tests.test_investigation_mapper import build_synthetic_run

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_url_input_is_accepted_by_real_mode(monkeypatch):
    from app.adapters.url_fetcher import UrlFetchError
    from app.services import investigation_service

    run = build_synthetic_run()
    monkeypatch.setattr(
        investigation_service,
        "run_investigation",
        lambda raw, *, search, image_search, parallel=True: run,
    )
    monkeypatch.setattr(
        investigation_service,
        "fetch_url",
        lambda url, *, timeout, max_bytes: (_ for _ in ()).throw(
            UrlFetchError("offline in tests")
        ),
    )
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


def test_default_mode_runs_pipeline_and_maps_response(monkeypatch):
    from app.services import investigation_service

    run = build_synthetic_run()
    monkeypatch.setattr(
        investigation_service,
        "run_investigation",
        lambda raw, *, search, image_search, parallel=True: run,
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

    guidance = body["guidance"]
    assert guidance["statements"]
    assert guidance["guidedQuestion"]
    assert guidance["boundary"]["no_verdict"]
    assert "for you to judge" in guidance["boundary"]["significance_is_yours"]


def test_default_mode_never_surfaces_demo_content(monkeypatch):
    """Kyodo/demo fixture content must never leak into a real run.

    The demo payload is gone from the product. Any real-run response that
    mentions the bundled demo's fingerprint (Kyodo, the Vizag earthquake)
    means fixture content reached the wire — a hard regression.
    """
    from app.services import investigation_service

    run = build_synthetic_run()
    monkeypatch.setattr(
        investigation_service,
        "run_investigation",
        lambda raw, *, search, image_search, parallel=True: run,
    )
    response = client.post(
        "/api/investigations",
        json={"type": "text", "content": "A bridge collapsed in Mumbai today."},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["id"] != "demo-vizag-earthquake"
    assert body["id"].startswith("inv-")
    assert body["assessment"] == "NO_VERDICT"
    serialized = response.text.lower()
    assert "kyodo" not in serialized
    assert "noto peninsula" not in serialized
    assert "vizag" not in serialized
