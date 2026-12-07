from datetime import date
from decimal import Decimal
from typing import List

from pydantic import BaseModel

from app.schemas.analytics import CategoryBreakdownItem, MonthlyTrendPoint
from app.schemas.transaction import TransactionOut


class FinancialReportResponse(BaseModel):
    report_type: str  # monthly | annual | custom
    start_date: date
    end_date: date
    period_label: str
    currency: str
    total_income: Decimal
    total_expenses: Decimal
    net_savings: Decimal
    savings_rate_pct: float
    transaction_count: int
    category_breakdown: List[CategoryBreakdownItem]
    monthly_breakdown: List[MonthlyTrendPoint]
    top_expenses: List[TransactionOut]
