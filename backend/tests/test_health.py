from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_reports_scaffold_without_claiming_provider_access():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["mode"] == "scaffold"
    assert body["provider_integrations"] == "not_configured"
