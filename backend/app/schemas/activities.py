from typing import Optional, List
from pydantic import BaseModel, Field
from .common import ProviderSource, Currency


class ActivityOption(BaseModel):
    id: str
    title: str
    description: str
    location: str
    category: str
    estimated_duration_minutes: int = 120
    cost: float = 0.0
    currency: Currency = Currency.USD
    booking_required: bool = False
    source: ProviderSource
    tags: List[str] = Field(default_factory=list)
