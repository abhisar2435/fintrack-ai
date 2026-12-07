from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.category import CategoryOut


class BudgetCreate(BaseModel):
    category_id: Optional[UUID] = None
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=2000, le=2100)
    amount_limit: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    alert_threshold_pct: int = Field(default=80, ge=10, le=100)


class BudgetUpdate(BaseModel):
    amount_limit: Optional[Decimal] = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    alert_threshold_pct: Optional[int] = Field(default=None, ge=10, le=100)


class BudgetOut(BaseModel):
    id: UUID
    category_id: Optional[UUID] = None
    category: Optional[CategoryOut] = None
    month: int
    year: int
    amount_limit: Decimal
    alert_threshold_pct: int
    spent_amount: Decimal = Decimal("0.00")
    remaining_amount: Decimal = Decimal("0.00")
    utilization_pct: float = 0.0
    status: str = "on_track"  # on_track | approaching_limit | exceeded
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class BudgetSummaryResponse(BaseModel):
    month: int
    year: int
    total_budgeted: Decimal
    total_spent: Decimal
    overall_utilization_pct: float
    budgets: List[BudgetOut]


class BudgetHistoryItem(BaseModel):
    month: int
    year: int
    label: str
    planned: Decimal
    actual: Decimal
    utilization_pct: float


class FinancialGoalCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    target_amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    current_amount: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=12, decimal_places=2)
    target_date: Optional[date] = None
    category: str = Field(default="Savings", max_length=48)


class FinancialGoalUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=120)
    target_amount: Optional[Decimal] = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    current_amount: Optional[Decimal] = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    target_date: Optional[date] = None
    category: Optional[str] = Field(default=None, max_length=48)
    status: Optional[str] = Field(default=None, pattern="^(active|completed|paused)$")


class FinancialGoalOut(BaseModel):
    id: UUID
    title: str
    target_amount: Decimal
    current_amount: Decimal
    target_date: Optional[date] = None
    category: str
    status: str
    progress_pct: float = 0.0
    created_at: datetime

    model_config = {"from_attributes": True}
