from typing import List, Optional
from pydantic import BaseModel, Field
from .brief import TripBriefCreate
from .common import APIError


class ParsedPreferenceResult(BaseModel):
    extracted_brief: Optional[TripBriefCreate] = None
    confidence: float = Field(..., ge=0.0, le=1.0, description="Overall parsing confidence score")
    unresolved_fields: List[str] = Field(default_factory=list, description="Fields requiring user clarification")
    clarifying_questions: List[str] = Field(default_factory=list, description="Questions to ask user")
    assumptions_made: List[str] = Field(default_factory=list, description="Assumptions made during parsing")
    raw_prompt_summary: str = Field(..., description="Short summary of parsed input")


class ParsePreferenceRequest(BaseModel):
    prompt: str = Field(..., min_length=3, max_length=1000, description="Natural language trip description")
