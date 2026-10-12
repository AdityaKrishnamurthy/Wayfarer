from datetime import date
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field, model_validator
from .common import Currency


class TravelPace(str, Enum):
    RELAXED = "relaxed"
    BALANCED = "balanced"
    FAST = "fast"


class TripBriefCreate(BaseModel):
    origin: str = Field(..., min_length=2, max_length=100, description="Departure location or airport")
    destination: str = Field(..., min_length=2, max_length=100, description="Destination city/region")
    start_date: date = Field(..., description="Trip start date (YYYY-MM-DD)")
    end_date: date = Field(..., description="Trip end date (YYYY-MM-DD)")
    travellers_count: int = Field(1, ge=1, le=50, description="Number of travellers")
    currency: Currency = Field(Currency.USD, description="Target currency for budgeting")
    budget: float = Field(..., gt=0, description="Target total budget amount")
    interests: List[str] = Field(default_factory=list, description="List of interests e.g. food, history, nature")
    pace: TravelPace = Field(TravelPace.BALANCED, description="Travel pace preference")
    accessibility_needs: Optional[str] = Field(None, max_length=500, description="Mobility or dietary requirements")
    hard_constraints: List[str] = Field(default_factory=list, description="Must-have requirements")
    soft_preferences: List[str] = Field(default_factory=list, description="Nice-to-have preferences")

    @model_validator(mode="after")
    def validate_dates(self):
        if self.start_date > self.end_date:
            raise ValueError("start_date cannot be after end_date")
        return self


class TripBriefUpdate(BaseModel):
    origin: Optional[str] = Field(None, min_length=2, max_length=100)
    destination: Optional[str] = Field(None, min_length=2, max_length=100)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    travellers_count: Optional[int] = Field(None, ge=1, le=50)
    currency: Optional[Currency] = None
    budget: Optional[float] = Field(None, gt=0)
    interests: Optional[List[str]] = None
    pace: Optional[TravelPace] = None
    accessibility_needs: Optional[str] = Field(None, max_length=500)
    hard_constraints: Optional[List[str]] = None
    soft_preferences: Optional[List[str]] = None

    @model_validator(mode="after")
    def validate_dates_if_both(self):
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValueError("start_date cannot be after end_date")
        return self


class TripBrief(TripBriefCreate):
    id: str = Field(..., description="Unique trip ID")
    confirmed_by_user: bool = Field(False, description="Whether the user reviewed and confirmed the brief")
