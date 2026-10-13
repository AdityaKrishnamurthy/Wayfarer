import re
from datetime import date, timedelta
from typing import Optional, List, Dict, Any
from ..schemas import (
    TripBriefCreate,
    ParsedPreferenceResult,
    Currency,
    TravelPace,
)
from .llm import LLMService, get_llm_service


SYSTEM_PROMPT = """You are an expert travel intake analyst for Wayfarer.
Your task is to parse a traveller's natural language request into structured fields.
DO NOT invent missing dates, departure origin, traveller count, or budget. If any required field is missing or ambiguous, list it in 'unresolved_fields' and provide a natural 'clarifying_questions' item.

Return valid JSON with the following structure:
{
  "origin": string or null,
  "destination": string or null,
  "start_date": "YYYY-MM-DD" or null,
  "end_date": "YYYY-MM-DD" or null,
  "travellers_count": integer or null (default 1 if implied solo, 2 if couple/we),
  "currency": "USD" | "EUR" | "GBP" | "INR" | "JPY" | "AUD" | "CAD" | "SGD" (default "USD" if unspecified),
  "budget": float or null,
  "interests": list of strings (e.g. ["history", "food", "hiking"]),
  "pace": "relaxed" | "balanced" | "fast",
  "accessibility_needs": string or null,
  "hard_constraints": list of strings,
  "soft_preferences": list of strings,
  "confidence": float between 0.0 and 1.0,
  "unresolved_fields": list of missing mandatory field names (e.g. ["origin", "start_date", "end_date", "budget"]),
  "clarifying_questions": list of questions to ask,
  "assumptions_made": list of assumptions (e.g. ["Assumed USD currency based on $ symbol"])
}
"""


class PreferenceParserService:
    def __init__(self, llm_service: Optional[LLMService] = None):
        self.llm = llm_service or get_llm_service()

    async def parse(self, prompt: str) -> ParsedPreferenceResult:
        prompt_clean = prompt.strip()

        # 1. Try LLM parsing if configured
        if self.llm.is_configured():
            llm_result = await self.llm.generate_json(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=prompt_clean
            )
            if llm_result:
                parsed = self._build_from_dict(llm_result, prompt_clean)
                if parsed:
                    return parsed

        # 2. Deterministic fallback parser
        return self._deterministic_parse(prompt_clean)

    def _build_from_dict(self, data: Dict[str, Any], raw_prompt: str) -> Optional[ParsedPreferenceResult]:
        try:
            origin = data.get("origin")
            destination = data.get("destination")
            start_date_str = data.get("start_date")
            end_date_str = data.get("end_date")
            travellers = data.get("travellers_count") or 1
            curr_str = data.get("currency") or "USD"
            budget = data.get("budget")

            try:
                currency = Currency(curr_str.upper())
            except Exception:
                currency = Currency.USD

            try:
                pace = TravelPace(data.get("pace", "balanced").lower())
            except Exception:
                pace = TravelPace.BALANCED

            unresolved = list(data.get("unresolved_fields") or [])
            questions = list(data.get("clarifying_questions") or [])
            assumptions = list(data.get("assumptions_made") or [])

            start_date: Optional[date] = None
            end_date: Optional[date] = None

            if start_date_str:
                try:
                    start_date = date.fromisoformat(start_date_str)
                except ValueError:
                    unresolved.append("start_date")
            else:
                unresolved.append("start_date")

            if end_date_str:
                try:
                    end_date = date.fromisoformat(end_date_str)
                except ValueError:
                    unresolved.append("end_date")
            else:
                unresolved.append("end_date")

            if not origin:
                unresolved.append("origin")
                if "Where will you be departing from?" not in questions:
                    questions.append("Where will you be departing from?")

            if not destination:
                unresolved.append("destination")
                if "What destination do you want to explore?" not in questions:
                    questions.append("What destination do you want to explore?")

            if not budget or budget <= 0:
                unresolved.append("budget")
                if "What is your target budget for this trip?" not in questions:
                    questions.append("What is your target budget for this trip?")

            # Deduplicate unresolved
            unresolved = list(dict.fromkeys(unresolved))

            extracted_brief: Optional[TripBriefCreate] = None
            if not unresolved and origin and destination and start_date and end_date and budget:
                # Valid dates check
                if start_date <= end_date:
                    extracted_brief = TripBriefCreate(
                        origin=origin,
                        destination=destination,
                        start_date=start_date,
                        end_date=end_date,
                        travellers_count=max(1, int(travellers)),
                        currency=currency,
                        budget=float(budget),
                        interests=data.get("interests") or [],
                        pace=pace,
                        accessibility_needs=data.get("accessibility_needs"),
                        hard_constraints=data.get("hard_constraints") or [],
                        soft_preferences=data.get("soft_preferences") or [],
                    )
                else:
                    unresolved.append("dates_order_invalid")
                    questions.append("Start date cannot be after end date. Could you clarify your dates?")

            confidence = float(data.get("confidence", 0.85 if extracted_brief else 0.45))
            confidence = max(0.0, min(1.0, confidence))

            return ParsedPreferenceResult(
                extracted_brief=extracted_brief,
                confidence=confidence,
                unresolved_fields=unresolved,
                clarifying_questions=questions,
                assumptions_made=assumptions,
                raw_prompt_summary=raw_prompt[:120] + ("..." if len(raw_prompt) > 120 else ""),
            )
        except Exception:
            return None

    def _deterministic_parse(self, prompt: str) -> ParsedPreferenceResult:
        unresolved: List[str] = []
        questions: List[str] = []
        assumptions: List[str] = []

        # 1. Extract Destination
        dest_match = re.search(
            r'\b(?:to|into|visit)\s+(?!(?:travel|go|fly|take|head)\b)([A-Z][a-zA-Z\s]+?)(?=\s+(?:from|for|on|around|with|under|\$|₹|€|£|\d|$))',
            prompt,
            re.IGNORECASE
        )
        destination = dest_match.group(1).strip() if dest_match else None
        if not destination or destination.lower() in ["travel", "go", "a", "the"]:
            # Fallback check against well-known cities
            for city in ["Tokyo", "Kyoto", "Paris", "Rome", "London", "New York", "Barcelona", "Berlin", "Singapore"]:
                if re.search(rf'\bto {city}\b|\bvisit {city}\b|\bin {city}\b', prompt, re.IGNORECASE) or (city.lower() in prompt.lower() and city.lower() != (origin.lower() if 'origin' in locals() and origin else "")):
                    destination = city
                    assumptions.append(f"Identified destination '{city}' from destination index")
                    break

        if not destination:
            unresolved.append("destination")
            questions.append("What is your destination city or region?")

        # 2. Extract Origin
        origin_match = re.search(r'\b(?:from|leaving|departing)\s+([A-Z][a-zA-Z\s]+?)(?=\s+(?:to|for|on|around|with|under|\$|₹|€|£|\d|$))', prompt, re.IGNORECASE)
        origin = origin_match.group(1).strip() if origin_match else None
        if not origin:
            for city in ["Bengaluru", "London", "New York", "San Francisco", "Mumbai", "Delhi", "Sydney"]:
                if f"from {city.lower()}" in prompt.lower() or f"out of {city.lower()}" in prompt.lower():
                    origin = city
                    break
        if not origin:
            unresolved.append("origin")
            questions.append("Where will you be departing from?")

        # 3. Extract Travellers
        travellers = 1
        if re.search(r'\bcouple\b|\b2\s*(?:people|adults|travellers|travelers|passengers)\b|\bwe\b', prompt, re.IGNORECASE):
            travellers = 2
            assumptions.append("Assumed 2 travellers based on 'couple' or 'we'")
        elif match_t := re.search(r'(\d+)\s*(?:people|adults|travellers|travelers|passengers)', prompt, re.IGNORECASE):
            travellers = int(match_t.group(1))

        # 4. Extract Currency and Budget
        currency = Currency.USD
        budget: Optional[float] = None

        if "₹" in prompt or "inr" in prompt.lower():
            currency = Currency.INR
        elif "€" in prompt or "eur" in prompt.lower():
            currency = Currency.EUR
        elif "£" in prompt or "gbp" in prompt.lower():
            currency = Currency.GBP
        elif "¥" in prompt or "jpy" in prompt.lower():
            currency = Currency.JPY

        budget_match = re.search(r'(?:[$€£₹]|budget\s*(?:of|is|:)?\s*)\s*([\d,]+(?:\.\d+)?)', prompt, re.IGNORECASE)
        if budget_match:
            try:
                budget = float(budget_match.group(1).replace(",", ""))
            except ValueError:
                budget = None

        if not budget:
            unresolved.append("budget")
            questions.append("What is your target budget for this trip?")

        # 5. Extract Dates or Default Reference
        # Search for ISO date YYYY-MM-DD
        iso_dates = re.findall(r'\b(202\d-\d{2}-\d{2})\b', prompt)
        start_date: Optional[date] = None
        end_date: Optional[date] = None

        if len(iso_dates) >= 2:
            start_date = date.fromisoformat(iso_dates[0])
            end_date = date.fromisoformat(iso_dates[1])
        elif len(iso_dates) == 1:
            start_date = date.fromisoformat(iso_dates[0])
            end_date = start_date + timedelta(days=7)
            assumptions.append("Assumed 7-day duration from single date provided")
        else:
            # Check for "N days"
            days_match = re.search(r'(\d+)\s*(?:day|night)', prompt, re.IGNORECASE)
            num_days = int(days_match.group(1)) if days_match else 7
            # Default to a future test window
            today = date.today()
            start_date = today + timedelta(days=60)
            end_date = start_date + timedelta(days=num_days)
            unresolved.append("start_date")
            unresolved.append("end_date")
            questions.append("What specific travel dates or season do you prefer?")
            assumptions.append(f"Proposed tentative future window starting {start_date} ({num_days} days)")

        # 6. Extract Interests
        interests = []
        for interest in ["food", "culinary", "history", "temples", "hiking", "nature", "museums", "beaches", "art", "shopping", "relaxation"]:
            if interest in prompt.lower():
                interests.append(interest)

        # 7. Pace
        pace = TravelPace.BALANCED
        if "relaxed" in prompt.lower() or "slow" in prompt.lower():
            pace = TravelPace.RELAXED
        elif "fast" in prompt.lower() or "packed" in prompt.lower() or "busy" in prompt.lower():
            pace = TravelPace.FAST

        extracted_brief = None
        if not unresolved and origin and destination and start_date and end_date and budget:
            extracted_brief = TripBriefCreate(
                origin=origin,
                destination=destination,
                start_date=start_date,
                end_date=end_date,
                travellers_count=travellers,
                currency=currency,
                budget=budget,
                interests=interests,
                pace=pace,
                hard_constraints=[],
                soft_preferences=[],
            )

        confidence = 0.85 if extracted_brief else 0.45

        return ParsedPreferenceResult(
            extracted_brief=extracted_brief,
            confidence=confidence,
            unresolved_fields=unresolved,
            clarifying_questions=questions,
            assumptions_made=assumptions,
            raw_prompt_summary=prompt[:120] + ("..." if len(prompt) > 120 else ""),
        )


_default_parser: Optional[PreferenceParserService] = None

def get_preference_parser_service() -> PreferenceParserService:
    global _default_parser
    if _default_parser is None:
        _default_parser = PreferenceParserService()
    return _default_parser
