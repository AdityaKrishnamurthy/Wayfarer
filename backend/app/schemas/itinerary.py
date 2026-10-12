from datetime import date
from typing import List, Optional
from pydantic import BaseModel, Field
from .activities import ActivityOption


class ItinerarySlot(BaseModel):
    time_window: str = Field(..., description="e.g. morning, afternoon, evening")
    title: str
    description: str
    activity: Optional[ActivityOption] = None
    estimated_cost: float = 0.0
    transfer_notes: Optional[str] = None


class ItineraryDay(BaseModel):
    day_number: int
    date: date
    title: str
    slots: List[ItinerarySlot] = Field(default_factory=list)
    daily_cost: float = 0.0
    notes: Optional[str] = None


class ItineraryPlan(BaseModel):
    days: List[ItineraryDay] = Field(default_factory=list)
    total_days: int = 0
    pacing_notes: Optional[str] = None
