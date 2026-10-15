from datetime import datetime, timezone
from enum import Enum
from typing import Optional, Any
from pydantic import BaseModel, Field


def utc_now() -> datetime:
    """Timezone-aware UTC timestamp; serialises with +00:00 so browsers do not read it as local time."""
    return datetime.now(timezone.utc)


class Freshness(str, Enum):
    LIVE = "live"
    CACHED = "cached"
    ESTIMATED = "estimated"
    DEMO = "demo"


class ProviderSource(BaseModel):
    provider: str = Field(..., description="Provider name (e.g. Amadeus, OpenTripMap, Demo)")
    external_id: Optional[str] = Field(None, description="Identifier at provider")
    url: Optional[str] = Field(None, description="Direct URL to provider source")
    retrieved_at: datetime = Field(default_factory=utc_now, description="UTC timestamp of retrieval")
    freshness: Freshness = Field(Freshness.DEMO, description="Freshness status of this result")


class Currency(str, Enum):
    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"
    INR = "INR"
    JPY = "JPY"
    AUD = "AUD"
    CAD = "CAD"
    SGD = "SGD"


class ErrorCode(str, Enum):
    VALIDATION_ERROR = "VALIDATION_ERROR"
    NOT_FOUND = "NOT_FOUND"
    PROVIDER_ERROR = "PROVIDER_ERROR"
    RATE_LIMITED = "RATE_LIMITED"
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class APIError(BaseModel):
    code: ErrorCode
    message: str
    details: Optional[Any] = None
