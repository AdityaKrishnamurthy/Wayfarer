from datetime import datetime
from typing import Optional, List, Dict
from pydantic import BaseModel, Field
from .brief import TripBrief
from .flights import FlightOption
from .hotels import HotelOption
from .activities import ActivityOption
from .itinerary import ItineraryPlan
from .budget import BudgetSummary
from .envelope import AgentResultEnvelope, AgentStatus
from .common import utc_now


class TripPlan(BaseModel):
    trip_id: str
    brief: TripBrief
    selected_flights: List[FlightOption] = Field(default_factory=list)
    flight_options: List[FlightOption] = Field(default_factory=list)
    selected_hotel: Optional[HotelOption] = None
    hotel_options: List[HotelOption] = Field(default_factory=list)
    selected_activities: List[ActivityOption] = Field(default_factory=list)
    activity_options: List[ActivityOption] = Field(default_factory=list)
    itinerary: Optional[ItineraryPlan] = None
    budget: Optional[BudgetSummary] = None
    agent_envelopes: Dict[str, AgentResultEnvelope] = Field(default_factory=dict)
    validation_warnings: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    def clear_research(self) -> None:
        """Drop all agent outputs so nothing from an earlier brief or run survives."""
        self.selected_flights = []
        self.flight_options = []
        self.selected_hotel = None
        self.hotel_options = []
        self.selected_activities = []
        self.activity_options = []
        self.itinerary = None
        self.budget = None
        self.agent_envelopes = {}
        self.validation_warnings = []


class TripSelectionUpdate(BaseModel):
    flight_id: Optional[str] = Field(None, max_length=200, description="ID of a flight from flight_options")
    hotel_id: Optional[str] = Field(None, max_length=200, description="ID of a hotel from hotel_options")


class TripListItem(BaseModel):
    id: str
    destination: str
    origin: str
    start_date: str
    end_date: str
    budget: float
    currency: str
    status: str
    created_at: datetime
