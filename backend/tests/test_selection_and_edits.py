import asyncio
from fastapi.testclient import TestClient
from app.main import app
from app.schemas import AgentResultEnvelope, AgentStatus
from app.orchestration import TripOrchestrator
from app.orchestration.orchestrator import RESEARCH_TIMEOUT_S

client = TestClient(app)

PAYLOAD = {
    "origin": "Paris, France",
    "destination": "Rome, Italy",
    "start_date": "2027-05-01",
    "end_date": "2027-05-05",
    "travellers_count": 2,
    "currency": "EUR",
    "budget": 3000.0,
    "interests": ["food", "history"],
    "pace": "balanced",
}


def _researched_trip():
    trip_id = client.post("/api/v1/trips", json=PAYLOAD).json()["trip_id"]
    client.post(f"/api/v1/trips/{trip_id}/confirm")
    plan = client.post(f"/api/v1/trips/{trip_id}/run").json()
    assert plan["budget"] is not None
    return trip_id, plan


def test_selecting_hotel_persists_and_recomputes_budget():
    trip_id, plan = _researched_trip()
    current = plan["selected_hotel"]["id"]
    other = next(h for h in plan["hotel_options"] if h["id"] != current)

    res = client.put(f"/api/v1/trips/{trip_id}/selection", json={"hotel_id": other["id"]})
    assert res.status_code == 200
    updated = res.json()
    assert updated["selected_hotel"]["id"] == other["id"]
    accommodation = next(i for i in updated["budget"]["items"] if i["category"] == "accommodation")
    assert accommodation["amount"] == other["total_price"]

    # Persisted: a fresh read returns the same choice
    assert client.get(f"/api/v1/trips/{trip_id}").json()["selected_hotel"]["id"] == other["id"]


def test_selecting_flight_persists():
    trip_id, plan = _researched_trip()
    other = plan["flight_options"][-1]
    res = client.put(f"/api/v1/trips/{trip_id}/selection", json={"flight_id": other["id"]})
    assert res.status_code == 200
    flights = next(i for i in res.json()["budget"]["items"] if i["category"] == "flights")
    assert flights["amount"] == other["price"]


def test_selection_rejects_unknown_ids_and_empty_body():
    trip_id, _ = _researched_trip()
    assert client.put(f"/api/v1/trips/{trip_id}/selection", json={"hotel_id": "htl_not_mine"}).status_code == 422
    assert client.put(f"/api/v1/trips/{trip_id}/selection", json={}).status_code == 422
    assert client.put("/api/v1/trips/trip_missing/selection", json={"hotel_id": "x"}).status_code == 404


def test_changing_brief_clears_research_and_unconfirms():
    trip_id, _ = _researched_trip()
    res = client.put(f"/api/v1/trips/{trip_id}", json={"destination": "Lisbon, Portugal"})
    assert res.status_code == 200
    plan = res.json()
    assert plan["brief"]["destination"] == "Lisbon, Portugal"
    assert plan["brief"]["confirmed_by_user"] is False
    assert plan["flight_options"] == [] and plan["selected_hotel"] is None
    assert plan["budget"] is None and plan["itinerary"] is None


def test_unchanged_brief_update_keeps_research():
    trip_id, _ = _researched_trip()
    plan = client.put(f"/api/v1/trips/{trip_id}", json={"destination": PAYLOAD["destination"]}).json()
    assert plan["brief"]["confirmed_by_user"] is True
    assert plan["budget"] is not None


class _FailingAgent:
    async def execute(self, brief):
        return AgentResultEnvelope(agent_name="Flight researcher", status=AgentStatus.FAILED, data=[])


def test_rerun_does_not_keep_stale_results_from_failed_agent():
    trip_id, plan = _researched_trip()
    assert plan["flight_options"]
    orchestrator = TripOrchestrator(flight_agent=_FailingAgent())
    rerun = asyncio.run(orchestrator.run(trip_id))
    assert rerun.flight_options == []
    assert rerun.selected_flights == []


def test_research_timeout_allows_live_provider_latency():
    assert RESEARCH_TIMEOUT_S >= 30
