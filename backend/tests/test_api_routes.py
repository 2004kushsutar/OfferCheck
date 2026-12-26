from fastapi.testclient import TestClient

from app.main import app


def test_api_info_endpoint():
    with TestClient(app) as client:
        res = client.get("/api")
        assert res.status_code == 200
        body = res.json()
        assert body["name"] == "OfferCheck"
        assert "endpoints" in body


def test_health_endpoint():
    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        body = res.json()
        assert "database_connected" in body
        assert "you_api_configured" in body


def test_analyze_job_rejects_empty_payload():
    with TestClient(app) as client:
        res = client.post("/api/jobs/analyze", json={})
        assert res.status_code == 422


def test_analyze_job_rejects_ssrf_url():
    with TestClient(app) as client:
        res = client.post(
            "/api/jobs/analyze",
            json={"job_url": "http://127.0.0.1:8080/internal"},
        )
        assert res.status_code == 400
