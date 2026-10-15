from datetime import date, timedelta
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _payload(start, end):
    return {
        "origin": "Paris, France",
        "destination": "Rome, Italy",
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "travellers_count": 1,
        "currency": "EUR",
        "budget": 1500.0,
    }


def test_past_start_date_is_rejected():
    yesterday = date.today() - timedelta(days=1)
    res = client.post("/api/v1/trips", json=_payload(yesterday, yesterday + timedelta(days=3)))
    assert res.status_code == 422
    assert "past" in res.text


def test_today_is_accepted():
    res = client.post("/api/v1/trips", json=_payload(date.today(), date.today() + timedelta(days=2)))
    assert res.status_code == 201


def test_editing_into_the_past_is_rejected():
    start = date.today() + timedelta(days=30)
    trip_id = client.post("/api/v1/trips", json=_payload(start, start + timedelta(days=3))).json()["trip_id"]
    res = client.put(f"/api/v1/trips/{trip_id}", json={"start_date": (date.today() - timedelta(days=2)).isoformat()})
    assert res.status_code == 422


def test_timestamps_carry_utc_offset():
    start = date.today() + timedelta(days=30)
    trip_id = client.post("/api/v1/trips", json=_payload(start, start + timedelta(days=3))).json()["trip_id"]
    client.post(f"/api/v1/trips/{trip_id}/confirm")
    plan = client.post(f"/api/v1/trips/{trip_id}/run").json()
    retrieved_at = plan["flight_options"][0]["source"]["retrieved_at"]
    assert retrieved_at.endswith("Z") or retrieved_at.endswith("+00:00")
    assert plan["updated_at"].endswith("Z") or plan["updated_at"].endswith("+00:00")
