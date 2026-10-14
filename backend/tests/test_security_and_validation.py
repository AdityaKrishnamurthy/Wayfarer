import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_oversized_payload_rejection():
    # Massive prompt payload should be rejected by validation
    payload = {"prompt": "A" * 15000}
    res = client.post("/api/v1/trips/parse-preference", json=payload)
    assert res.status_code == 422
    assert res.json()["code"] == "VALIDATION_ERROR"


def test_sql_injection_trip_id_safety():
    # Attempt SQL injection in trip_id path parameter
    malicious_id = "trip_1'; DROP TABLE trips; --"
    res = client.get(f"/api/v1/trips/{malicious_id}")
    assert res.status_code == 404
    # Ensure database is still intact
    list_res = client.get("/api/v1/trips")
    assert list_res.status_code == 200


def test_no_secret_leaked_in_errors():
    # Send malformed trip payload
    res = client.post("/api/v1/trips", json={"origin": "NYC"})
    assert res.status_code == 422
    body = res.text
    assert "gsk_" not in body
    assert "SECRET" not in body
    assert "KEY" not in body.upper() or "VALIDATION_ERROR" in body
