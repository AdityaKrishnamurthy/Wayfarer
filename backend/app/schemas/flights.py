from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from .common import ProviderSource, Currency


class FlightSegment(BaseModel):
    departure_airport: str
    arrival_airport: str
    departure_time: datetime
    arrival_time: datetime
    carrier: str
    flight_number: str
    duration_minutes: int


class FlightOption(BaseModel):
    id: str
    airline: str
    flight_number: str
    departure_airport: str
    arrival_airport: str
    departure_time: datetime
    arrival_time: datetime
    duration_minutes: int
    stops: int = 0
    price: float
    currency: Currency
    cabin_class: str = "economy"
    segments: List[FlightSegment] = Field(default_factory=list)
    source: ProviderSource
