"""Phase 2 baseline health and security header tests."""

from fastapi.testclient import TestClient

from app.main import app


def test_health_check_returns_ok() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "scamshield-ai-module-01"


def test_security_headers_present() -> None:
    client = TestClient(app)
    response = client.get("/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"


def test_single_origin_spa_serving_and_api_404_isolation() -> None:
    client = TestClient(app)
    root_res = client.get("/")
    assert root_res.status_code == 200
    assert "text/html" in root_res.headers["content-type"]
    assert "ScamShield AI" in root_res.text

    route_res = client.get("/message-intelligence")
    assert route_res.status_code == 200
    assert "text/html" in route_res.headers["content-type"]

    missing_api = client.get("/api/v1/nonexistent-endpoint")
    assert missing_api.status_code == 404
    assert missing_api.json()["detail"] == "API endpoint not found"
