import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.preference_parser import PreferenceParserService

client = TestClient(app)


def test_parse_preference_endpoint_full():
    payload = {
        "prompt": "We want to travel from London to Kyoto from 2027-04-10 to 2027-04-20 with a budget of $4500 for a couple interested in food and history."
    }
    response = client.post("/api/v1/trips/parse-preference", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert "confidence" in data
    assert data["confidence"] > 0
    assert "unresolved_fields" in data
    assert "clarifying_questions" in data
    # Check extracted brief if parsed
    if data["extracted_brief"]:
        brief = data["extracted_brief"]
        assert brief["origin"] in ["London", "London, UK"] or "London" in brief["origin"]
        assert "Kyoto" in brief["destination"]
        assert brief["travellers_count"] == 2
        assert brief["budget"] == 4500.0


def test_parse_preference_missing_origin():
    payload = {
        "prompt": "I want a trip to Tokyo from 2027-10-01 to 2027-10-10 with a budget of $3000."
    }
    response = client.post("/api/v1/trips/parse-preference", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "origin" in data["unresolved_fields"]
    assert any("departing" in q.lower() or "origin" in q.lower() for q in data["clarifying_questions"])


def test_parse_preference_missing_dates_and_budget():
    payload = {
        "prompt": "A relaxing vacation to Paris from London for 2 people."
    }
    response = client.post("/api/v1/trips/parse-preference", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "budget" in data["unresolved_fields"]
    assert any("budget" in q.lower() for q in data["clarifying_questions"])


def test_deterministic_parser_direct():
    service = PreferenceParserService()
    result = service._deterministic_parse("From Bengaluru to Tokyo from 2027-05-01 to 2027-05-10 with budget of $2500 for 2 adults")
    assert result.extracted_brief is not None
    assert result.extracted_brief.origin == "Bengaluru"
    assert result.extracted_brief.destination == "Tokyo"
    assert result.extracted_brief.budget == 2500.0
    assert result.extracted_brief.travellers_count == 2
