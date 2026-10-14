import pytest
from datetime import date
from fastapi.testclient import TestClient
from app.main import app
from app.schemas import TripPlan, AgentStatus, Currency, TravelPace
from app.orchestration import TripOrchestrator
from app.adapters.flights import DemoFlightAdapter
from app.adapters.hotels import DemoHotelAdapter
from app.adapters.activities import DemoActivitiesAdapter
from app.adapters.itinerary import ItineraryAgent
from app.adapters.budget import BudgetAgent
from app.db import get_trip_repository

client = TestClient(app)


def test_full_orchestration_workflow():
    payload = {
        "origin": "London, UK",
        "destination": "Kyoto, Japan",
        "start_date": "2027-04-10",
        "end_date": "2027-04-17",
        "travellers_count": 2,
        "currency": "USD",
        "budget": 4500.0,
        "interests": ["temples", "culinary"],
        "pace": "balanced",
    }
    # 1. Create trip
    create_res = client.post("/api/v1/trips", json=payload)
    assert create_res.status_code == 201
    trip_id = create_res.json()["trip_id"]

    # 2. Confirm brief
    confirm_res = client.post(f"/api/v1/trips/{trip_id}/confirm")
    assert confirm_res.status_code == 200
    assert confirm_res.json()["brief"]["confirmed_by_user"] is True

    # 3. Run orchestration
    run_res = client.post(f"/api/v1/trips/{trip_id}/run")
    assert run_res.status_code == 200
    plan = run_res.json()

    # 4. Assert all components are populated
    assert len(plan["flight_options"]) > 0
    assert plan["selected_hotel"] is not None
    assert len(plan["activity_options"]) > 0
    assert plan["itinerary"] is not None
    assert len(plan["itinerary"]["days"]) == 8  # 10 to 17 inclusive is 8 days
    assert plan["budget"] is not None
    assert plan["budget"]["total_estimated_cost"] > 0
    assert "flights" in plan["agent_envelopes"]
    assert "hotels" in plan["agent_envelopes"]
    assert "activities" in plan["agent_envelopes"]
    assert "itinerary" in plan["agent_envelopes"]
    assert "budget" in plan["agent_envelopes"]


def test_unconfirmed_brief_gates_research():
    payload = {
        "origin": "London, UK",
        "destination": "Kyoto, Japan",
        "start_date": "2027-04-10",
        "end_date": "2027-04-17",
        "travellers_count": 1,
        "currency": "USD",
        "budget": 2000.0,
    }
    create_res = client.post("/api/v1/trips", json=payload)
    trip_id = create_res.json()["trip_id"]

    # Run without confirming
    run_res = client.post(f"/api/v1/trips/{trip_id}/run")
    assert run_res.status_code == 200
    plan = run_res.json()
    # Research should NOT have executed
    assert len(plan["flight_options"]) == 0
    assert plan["selected_hotel"] is None


def test_partial_failure_resilience():
    # Setup mock orchestrator where flight search fails
    class FailingFlightAgent:
        async def execute(self, brief):
            from app.schemas import AgentResultEnvelope, AgentStatus, APIError, ErrorCode
            return AgentResultEnvelope(
                agent_name="Flight researcher",
                status=AgentStatus.FAILED,
                error=APIError(code=ErrorCode.PROVIDER_ERROR, message="Simulated carrier network timeout"),
                warnings=["Flights could not be retrieved."],
            )

    repo = get_trip_repository()
    orchestrator = TripOrchestrator(
        repo=repo,
        flight_agent=FailingFlightAgent(),
    )

    payload = {
        "origin": "Paris, France",
        "destination": "Rome, Italy",
        "start_date": "2027-05-01",
        "end_date": "2027-05-07",
        "travellers_count": 1,
        "currency": "EUR",
        "budget": 1500.0,
    }
    create_res = client.post("/api/v1/trips", json=payload)
    trip_id = create_res.json()["trip_id"]
    client.post(f"/api/v1/trips/{trip_id}/confirm")

    import asyncio
    updated_plan = asyncio.run(orchestrator.run(trip_id))

    # Flight agent failed
    assert updated_plan.agent_envelopes["flights"].status == AgentStatus.FAILED
    # But Hotel and Activities succeeded!
    assert updated_plan.agent_envelopes["hotels"].status == AgentStatus.SUCCESS
    assert updated_plan.agent_envelopes["activities"].status == AgentStatus.SUCCESS
    assert updated_plan.selected_hotel is not None
    assert updated_plan.itinerary is not None
    assert updated_plan.budget is not None
    assert any("flight" in w.lower() for w in updated_plan.validation_warnings)
