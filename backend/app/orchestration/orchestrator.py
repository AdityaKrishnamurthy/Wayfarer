import asyncio
import logging
import uuid
from typing import Optional
from ..schemas import (
    TripPlan,
    AgentStatus,
    AgentResultEnvelope,
    APIError,
    ErrorCode,
)
from ..db import TripRepository, get_trip_repository
from ..adapters.flights import FlightAgent
from ..adapters.hotels import HotelAgent
from ..adapters.activities import ActivitiesAgent
from ..adapters.itinerary import ItineraryAgent
from ..adapters.budget import BudgetAgent
from .validation import ValidationService

logger = logging.getLogger("wayfarer.orchestrator")

# Live provider searches (e.g. Duffel supplier timeout 15 s plus one retry) need more headroom
# than the in-process synthesis agents.
RESEARCH_TIMEOUT_S = 45.0
SYNTHESIS_TIMEOUT_S = 12.0


class TripOrchestrator:
    def __init__(
        self,
        repo: Optional[TripRepository] = None,
        flight_agent: Optional[FlightAgent] = None,
        hotel_agent: Optional[HotelAgent] = None,
        activities_agent: Optional[ActivitiesAgent] = None,
        itinerary_agent: Optional[ItineraryAgent] = None,
        budget_agent: Optional[BudgetAgent] = None,
    ):
        self.repo = repo or get_trip_repository()
        self.flight_agent = flight_agent or FlightAgent()
        self.hotel_agent = hotel_agent or HotelAgent()
        self.activities_agent = activities_agent or ActivitiesAgent()
        self.itinerary_agent = itinerary_agent or ItineraryAgent()
        self.budget_agent = budget_agent or BudgetAgent()
        self.validator = ValidationService()

    async def run(self, trip_id: str, *, force_refresh: bool = False) -> TripPlan:
        plan = self.repo.get_trip(trip_id)
        if not plan:
            raise ValueError(f"Trip {trip_id} not found")

        correlation_id = f"corr_{uuid.uuid4().hex[:8]}"
        logger.info(f"[{correlation_id}] Starting orchestration run for trip {trip_id} -> {plan.brief.destination}")

        # Gate check: brief confirmed
        if not plan.brief.confirmed_by_user:
            logger.info(f"[{correlation_id}] Brief not confirmed yet by user; skipping external research")
            return plan

        # Discard outputs of any earlier run so a now-failing agent cannot leave stale results behind
        plan.clear_research()

        # Step 1: Run research agents concurrently
        logger.info(f"[{correlation_id}] Launching parallel flight, hotel, and activities research")
        refresh = {"force_refresh": True} if force_refresh else {}
        flight_task = asyncio.create_task(self._safe_agent_call("flight", self.flight_agent.execute(plan.brief, **refresh), RESEARCH_TIMEOUT_S))
        hotel_task = asyncio.create_task(self._safe_agent_call("hotel", self.hotel_agent.execute(plan.brief, **refresh), RESEARCH_TIMEOUT_S))
        act_task = asyncio.create_task(self._safe_agent_call("activities", self.activities_agent.execute(plan.brief, **refresh), RESEARCH_TIMEOUT_S))

        flight_env, hotel_env, act_env = await asyncio.gather(flight_task, hotel_task, act_task)

        plan.agent_envelopes["flights"] = flight_env
        plan.agent_envelopes["hotels"] = hotel_env
        plan.agent_envelopes["activities"] = act_env

        if flight_env.status == AgentStatus.SUCCESS and flight_env.data:
            plan.flight_options = flight_env.data
            plan.selected_flights = [flight_env.data[0]]

        if hotel_env.status == AgentStatus.SUCCESS and hotel_env.data:
            plan.hotel_options = hotel_env.data
            plan.selected_hotel = hotel_env.data[0]

        if act_env.status == AgentStatus.SUCCESS and act_env.data:
            plan.activity_options = act_env.data
            plan.selected_activities = act_env.data[:4]

        await self._synthesize(plan, correlation_id)
        logger.info(f"[{correlation_id}] Orchestration completed with {len(plan.validation_warnings)} validation warnings")
        return self.repo.save_trip(plan)

    async def reselect(self, trip_id: str, flight_id: Optional[str], hotel_id: Optional[str]) -> TripPlan:
        """Apply a user's flight/hotel choice from stored options and recompute itinerary, budget and validation."""
        plan = self.repo.get_trip(trip_id)
        if not plan:
            raise ValueError(f"Trip {trip_id} not found")

        if flight_id is not None:
            flight = next((f for f in plan.flight_options if f.id == flight_id), None)
            if flight is None:
                raise LookupError(f"Flight {flight_id} is not one of this trip's options")
            plan.selected_flights = [flight]
        if hotel_id is not None:
            hotel = next((h for h in plan.hotel_options if h.id == hotel_id), None)
            if hotel is None:
                raise LookupError(f"Hotel {hotel_id} is not one of this trip's options")
            plan.selected_hotel = hotel

        await self._synthesize(plan, f"corr_{uuid.uuid4().hex[:8]}")
        return self.repo.save_trip(plan)

    async def _synthesize(self, plan: TripPlan, correlation_id: str) -> None:
        # Step 2: Itinerary synthesis (requires activities and hotel)
        logger.info(f"[{correlation_id}] Constructing day-by-day itinerary plan")
        itin_env = await self._safe_agent_call(
            "itinerary",
            self.itinerary_agent.execute(
                brief=plan.brief,
                flights=plan.selected_flights,
                hotel=plan.selected_hotel,
                activities=plan.activity_options,
            )
        )
        plan.agent_envelopes["itinerary"] = itin_env
        if itin_env.status == AgentStatus.SUCCESS and itin_env.data:
            plan.itinerary = itin_env.data

        # Step 3: Deterministic budget calculation & trade-offs
        logger.info(f"[{correlation_id}] Computing deterministic budget and trade-offs")
        budget_env = await self._safe_agent_call(
            "budget",
            self.budget_agent.execute(
                brief=plan.brief,
                selected_flight=plan.selected_flights[0] if plan.selected_flights else None,
                flight_options=plan.flight_options,
                selected_hotel=plan.selected_hotel,
                hotel_options=plan.hotel_options,
                selected_activities=plan.selected_activities,
                itinerary=plan.itinerary,
            )
        )
        plan.agent_envelopes["budget"] = budget_env
        if budget_env.status == AgentStatus.SUCCESS and budget_env.data:
            plan.budget = budget_env.data

        # Step 4: Validation checks
        plan.validation_warnings = self.validator.validate_plan(plan)

    async def _safe_agent_call(self, agent_name: str, coro, timeout: float = SYNTHESIS_TIMEOUT_S) -> AgentResultEnvelope:
        try:
            return await asyncio.wait_for(coro, timeout=timeout)
        except asyncio.TimeoutError:
            logger.warning(f"Agent {agent_name} timed out")
            return AgentResultEnvelope(
                agent_name=agent_name,
                status=AgentStatus.FAILED,
                error=APIError(code=ErrorCode.PROVIDER_ERROR, message=f"Agent {agent_name} timed out after {timeout:.0f}s"),
                warnings=[f"{agent_name} took too long to respond."],
            )
        except Exception as e:
            logger.warning(f"Agent {agent_name} failed with exception: {e}")
            return AgentResultEnvelope(
                agent_name=agent_name,
                status=AgentStatus.FAILED,
                error=APIError(code=ErrorCode.INTERNAL_ERROR, message=str(e)),
                warnings=[f"Agent execution encountered an internal error: {str(e)}"],
            )


_default_orchestrator: Optional[TripOrchestrator] = None

def get_orchestrator() -> TripOrchestrator:
    global _default_orchestrator
    if _default_orchestrator is None:
        _default_orchestrator = TripOrchestrator()
    return _default_orchestrator
