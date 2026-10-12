from enum import Enum
from typing import Generic, TypeVar, Optional, List, Any
from pydantic import BaseModel, Field
from .common import ProviderSource, APIError

T = TypeVar("T")


class AgentStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    SKIPPED = "skipped"


class AgentResultEnvelope(BaseModel, Generic[T]):
    agent_name: str
    status: AgentStatus
    data: Optional[T] = None
    sources: List[ProviderSource] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    error: Optional[APIError] = None
    duration_ms: int = 0
