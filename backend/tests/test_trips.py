import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_create_and_get_trip_lifecycle():
    payload = {
        "origin": "London, UK",
        "destination": "Kyoto, Japan",
        "start_date": "2027-04-10",
        "end_date": "2027-04-20",
        "travellers_count": 2,
        "currency": "USD",
        "budget": 4500.0,
        "interests": ["temples", "culinary", "gardens"],
        "pace": "balanced",
        "hard_constraints": ["non-stop flight preferred"],
        "soft_preferences": ["quiet hotel near transport"]
    }

    # 1. Create trip
    res = client.post("/api/v1/trips", json=payload)
    assert res.status_code == 201, res.text
    data = res.json()
    assert "trip_id" in data
    assert data["brief"]["destination"] == "Kyoto, Japan"
    assert data["brief"]["confirmed_by_user"] is False
    trip_id = data["trip_id"]

    # 2. Get trip
    get_res = client.get(f"/api/v1/trips/{trip_id}")
    assert get_res.status_code == 200
    assert get_res.json()["trip_id"] == trip_id

    # 3. Update trip
    update_res = client.put(f"/api/v1/trips/{trip_id}", json={"budget": 5000.0, "pace": "relaxed"})
    assert update_res.status_code == 200
    assert update_res.json()["brief"]["budget"] == 5000.0
    assert update_res.json()["brief"]["pace"] == "relaxed"

    # 4. Confirm trip brief
    confirm_res = client.post(f"/api/v1/trips/{trip_id}/confirm")
    assert confirm_res.status_code == 200
    assert confirm_res.json()["brief"]["confirmed_by_user"] is True

    # 5. List trips
    list_res = client.get("/api/v1/trips")
    assert list_res.status_code == 200
    trips = list_res.json()
    assert any(t["id"] == trip_id for t in trips)

    # 6. Delete trip
    del_res = client.delete(f"/api/v1/trips/{trip_id}")
    assert del_res.status_code == 204

    # 7. Check 404 after deletion
    not_found_res = client.get(f"/api/v1/trips/{trip_id}")
    assert not_found_res.status_code == 404


def test_invalid_dates_validation():
    payload = {
        "origin": "Paris, France",
        "destination": "Rome, Italy",
        "start_date": "2027-05-15",
        "end_date": "2027-05-10",  # start_date > end_date
        "travellers_count": 2,
        "currency": "EUR",
        "budget": 2000.0
    }
    res = client.post("/api/v1/trips", json=payload)
    assert res.status_code == 422
    data = res.json()
    assert data["code"] == "VALIDATION_ERROR"


def test_invalid_travellers_count():
    payload = {
        "origin": "Paris, France",
        "destination": "Rome, Italy",
        "start_date": "2027-05-10",
        "end_date": "2027-05-15",
        "travellers_count": 0,  # Invalid: ge=1
        "currency": "EUR",
        "budget": 2000.0
    }
    res = client.post("/api/v1/trips", json=payload)
    assert res.status_code == 422
    assert res.json()["code"] == "VALIDATION_ERROR"


def test_invalid_budget():
    payload = {
        "origin": "Paris, France",
        "destination": "Rome, Italy",
        "start_date": "2027-05-10",
        "end_date": "2027-05-15",
        "travellers_count": 1,
        "currency": "EUR",
        "budget": -100.0  # Invalid: gt=0
    }
    res = client.post("/api/v1/trips", json=payload)
    assert res.status_code == 422
    assert res.json()["code"] == "VALIDATION_ERROR"


def test_invalid_currency():
    payload = {
        "origin": "Paris, France",
        "destination": "Rome, Italy",
        "start_date": "2027-05-10",
        "end_date": "2027-05-15",
        "travellers_count": 1,
        "currency": "FAKE_CURRENCY",
        "budget": 1000.0
    }
    res = client.post("/api/v1/trips", json=payload)
    assert res.status_code == 422
    assert res.json()["code"] == "VALIDATION_ERROR"
