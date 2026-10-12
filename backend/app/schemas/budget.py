from typing import List, Optional
from pydantic import BaseModel, Field
from .common import Currency


class BudgetItem(BaseModel):
    category: str
    description: str
    amount: float
    currency: Currency
    is_estimated: bool = False


class BudgetSummary(BaseModel):
    total_budget: float
    currency: Currency
    flight_cost: float = 0.0
    hotel_cost: float = 0.0
    activities_cost: float = 0.0
    contingency_allowance: float = 0.0
    total_estimated_cost: float = 0.0
    remaining_balance: float = 0.0
    is_within_budget: bool = True
    items: List[BudgetItem] = Field(default_factory=list)
    trade_off_suggestions: List[str] = Field(default_factory=list)
