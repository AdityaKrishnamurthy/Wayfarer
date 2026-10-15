import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import rate_limit


@pytest.mark.parametrize("trusted,expected", [("0", 429), ("1", 404)])
def test_research_budget_counts_clients_at_trusted_ingress(monkeypatch, trusted, expected):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("TRUST_RENDER_PROXY", trusted)
    monkeypatch.setattr(rate_limit.limit_research, "_counts", {})
    monkeypatch.setattr(rate_limit.limit_research, "_window_end", 0.0)
    monkeypatch.setattr(rate_limit, "monotonic", lambda: 1000.0)
    client = TestClient(app)
    url = "/api/v1/trips/absent/run"
    headers = {"CF-Connecting-IP": "192.0.2.1"}
    for _ in range(10):
        assert client.post(url, headers=headers).status_code == 404
    blocked = client.post(url + "?force_refresh=true", headers=headers)
    assert blocked.status_code == 429
    assert blocked.json()["detail"]["code"] == "RATE_LIMITED"
    assert blocked.headers["Retry-After"] == "3600"
    assert client.post(url, headers={"CF-Connecting-IP": "192.0.2.2"}).status_code == expected

    monkeypatch.setattr(rate_limit, "monotonic", lambda: 4600.0)
    assert client.post(url, headers=headers).status_code == 404
