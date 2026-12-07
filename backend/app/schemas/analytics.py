from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class SummaryMetrics(BaseModel):
    total_balance: Decimal
    total_income: Decimal
    total_expenses: Decimal
    monthly_income: Decimal
    monthly_expenses: Decimal
    monthly_savings: Decimal
    savings_percentage: float
    monthly_budget_limit: Decimal
    monthly_budget_utilization_pct: float
    income_change_pct: Optional[float] = None
    expense_change_pct: Optional[float] = None


class MonthlyTrendPoint(BaseModel):
    year: int
    month: int
    label: str
    income: Decimal
    expenses: Decimal
    savings: Decimal
    cumulative_savings: Decimal


class CategoryBreakdownItem(BaseModel):
    category_id: Optional[UUID] = None
    category_name: str
    color: str
    amount: Decimal
    percentage: float
    transaction_count: int


class RecurringExpenseItem(BaseModel):
    id: UUID
    description: str
    merchant: Optional[str] = None
    category_name: str
    amount: Decimal
    interval: str
    last_date: date
    next_expected_date: date
    source: str  # marked_recurring | pattern_detected


class UnusualSpendingAlert(BaseModel):
    transaction_id: UUID
    description: str
    merchant: Optional[str] = None
    category_name: str
    amount: Decimal
    category_average: Decimal
    z_score: float
    transaction_date: date
    explanation: str


class FinancialInsightItem(BaseModel):
    id: str
    type: str  # overspending | savings_opportunity | pattern | positive_trend | anomaly
    severity: str  # info | warning | critical | success
    title: str
    summary: str
    explanation: str
    potential_monthly_savings: Optional[Decimal] = None
    category_name: Optional[str] = None


class NotificationOut(BaseModel):
    id: UUID
    type: str
    title: str
    message: str
    severity: str
    is_read: bool
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class InsightsDashboardResponse(BaseModel):
    unusual_spending: List[UnusualSpendingAlert]
    recurring_expenses: List[RecurringExpenseItem]
    insights: List[FinancialInsightItem]
    category_comparisons: List[dict]
    monthly_summary_text: str
