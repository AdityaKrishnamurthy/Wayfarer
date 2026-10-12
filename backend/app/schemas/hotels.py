from typing import List, Optional
from pydantic import BaseModel, Field
from .common import ProviderSource, Currency


class HotelOption(BaseModel):
    id: str
    name: str
    location: str
    rating: Optional[float] = Field(None, ge=0.0, le=5.0)
    price_per_night: float
    nights: int = 1
    total_price: float
    currency: Currency
    amenities: List[str] = Field(default_factory=list)
    cancellation_policy: Optional[str] = None
    source: ProviderSource
