from datetime import date
import logging
import time
from typing import Any, Callable, Dict, List, Optional
import uuid

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.ml.forecasting import run_expense_forecast
from app.schemas.assistant import ToolExecutionTrace
from app.services.analytics_service import (
    detect_unusual_spending,
    generate_financial_insights,
    get_category_breakdown,
    get_monthly_trends,
    get_summary_metrics,
)
from app.services.budget_service import get_budget_summary
from app.services.transaction_service import list_transactions

logger = logging.getLogger("fintrack.ai.tools")


class EmptyInput(BaseModel):
    pass


class MonthYearInput(BaseModel):
    month: Optional[int] = Field(default=None, ge=1, le=12, description="Month 1-12; defaults to current month")
    year: Optional[int] = Field(default=None, ge=2000, le=2100, description="Year; defaults to current year")


class TransactionHistoryInput(BaseModel):
    limit: int = Field(default=10, ge=1, le=50)
    category_name: Optional[str] = Field(default=None, description="Optional category filter")
    tx_type: Optional[str] = Field(default=None, description="Optional 'income' or 'expense'")


class CompareMonthsInput(BaseModel):
    months: int = Field(default=3, ge=2, le=12, description="Number of recent months to compare")


class ForecastInput(BaseModel):
    horizon_months: int = Field(default=3, ge=1, le=6)


class FinancialToolRegistry:
    """
    User-scoped read-only tool suite executed through authorized backend services.
    Records an execution trace for every tool invocation.
    """

    def __init__(self, db: Session, user_id: uuid.UUID, currency: str = "USD") -> None:
        self.db = db
        self.user_id = user_id
        self.currency = currency
        self.traces: List[ToolExecutionTrace] = []
        self.collected_data: Dict[str, Any] = {}

    def _run_traced(self, name: str, args: Dict[str, Any], fn: Callable[[], Dict[str, Any]]) -> Dict[str, Any]:
        start = time.perf_counter()
        try:
            result = fn()
            elapsed = round((time.perf_counter() - start) * 1000.0, 2)
            summary = result.get("summary", f"Executed {name}")
            self.traces.append(
                ToolExecutionTrace(
                    tool_name=name,
                    arguments=args,
                    status="success",
                    summary=summary,
                    duration_ms=elapsed,
                )
            )
            self.collected_data[name] = result
            logger.info("AI tool executed | user=%s tool=%s duration_ms=%.2f", self.user_id, name, elapsed)
            return result
        except Exception as exc:
            elapsed = round((time.perf_counter() - start) * 1000.0, 2)
            logger.exception("AI tool error | user=%s tool=%s", self.user_id, name)
            self.traces.append(
                ToolExecutionTrace(
                    tool_name=name,
                    arguments=args,
                    status="error",
                    summary=f"Failed: {str(exc)}",
                    duration_ms=elapsed,
                )
            )
            return {"error": str(exc)}

    def get_total_balance(self) -> Dict[str, Any]:
        def _impl() -> Dict[str, Any]:
            m = get_summary_metrics(self.db, self.user_id)
            return {
                "currency": self.currency,
                "total_balance": float(m.total_balance),
                "total_income": float(m.total_income),
                "total_expenses": float(m.total_expenses),
                "summary": f"Balance ${float(m.total_balance):,.2f} (Income ${float(m.total_income):,.2f} - Expenses ${float(m.total_expenses):,.2f})",
            }
        return self._run_traced("get_total_balance", {}, _impl)

    def get_monthly_income(self, month: Optional[int] = None, year: Optional[int] = None) -> Dict[str, Any]:
        today = date.today()
        mo = month or today.month
        yr = year or today.year
        def _impl() -> Dict[str, Any]:
            m = get_summary_metrics(self.db, self.user_id, mo, yr)
            return {
                "period": f"{yr}-{mo:02d}",
                "monthly_income": float(m.monthly_income),
                "monthly_savings": float(m.monthly_savings),
                "savings_percentage": m.savings_percentage,
                "income_change_pct": m.income_change_pct,
                "summary": f"{yr}-{mo:02d} income: ${float(m.monthly_income):,.2f}, savings rate: {m.savings_percentage:.1f}%",
            }
        return self._run_traced("get_monthly_income", {"month": mo, "year": yr}, _impl)

    def get_monthly_expenses(self, month: Optional[int] = None, year: Optional[int] = None) -> Dict[str, Any]:
        today = date.today()
        mo = month or today.month
        yr = year or today.year
        def _impl() -> Dict[str, Any]:
            m = get_summary_metrics(self.db, self.user_id, mo, yr)
            return {
                "period": f"{yr}-{mo:02d}",
                "monthly_expenses": float(m.monthly_expenses),
                "monthly_income": float(m.monthly_income),
                "monthly_savings": float(m.monthly_savings),
                "savings_percentage": m.savings_percentage,
                "expense_change_pct": m.expense_change_pct,
                "summary": f"{yr}-{mo:02d} expenses: ${float(m.monthly_expenses):,.2f}",
            }
        return self._run_traced("get_monthly_expenses", {"month": mo, "year": yr}, _impl)

    def get_expenses_by_category(self, month: Optional[int] = None, year: Optional[int] = None) -> Dict[str, Any]:
        today = date.today()
        mo = month or today.month
        yr = year or today.year
        def _impl() -> Dict[str, Any]:
            cats = get_category_breakdown(self.db, self.user_id, mo, yr, "expense")
            items = [
                {
                    "category": c.category_name,
                    "amount": float(c.amount),
                    "percentage": c.percentage,
                    "transactions": c.transaction_count,
                }
                for c in cats
            ]
            top = f"{items[0]['category']} (${items[0]['amount']:,.2f}, {items[0]['percentage']:.1f}%)" if items else "None"
            return {
                "period": f"{yr}-{mo:02d}",
                "categories": items,
                "total_spent": round(sum(i["amount"] for i in items), 2),
                "summary": f"{len(items)} categories in {yr}-{mo:02d}; top: {top}",
            }
        return self._run_traced("get_expenses_by_category", {"month": mo, "year": yr}, _impl)

    def get_transaction_history(
        self, limit: int = 10, category_name: Optional[str] = None, tx_type: Optional[str] = None
    ) -> Dict[str, Any]:
        def _impl() -> Dict[str, Any]:
            res = list_transactions(
                self.db, self.user_id, tx_type=tx_type, page=1, page_size=min(limit, 50)
            )
            items = []
            for t in res.items:
                cname = t.category.name if t.category else "Other"
                if category_name and cname.lower() != category_name.lower():
                    continue
                items.append(
                    {
                        "date": t.transaction_date.isoformat(),
                        "type": t.type,
                        "category": cname,
                        "description": t.description,
                        "merchant": t.merchant,
                        "amount": float(t.amount),
                    }
                )
            return {
                "count": len(items),
                "total_matching": res.total,
                "transactions": items[:limit],
                "summary": f"Retrieved {len(items[:limit])} recent transactions",
            }
        return self._run_traced(
            "get_transaction_history",
            {"limit": limit, "category_name": category_name, "tx_type": tx_type},
            _impl,
        )

    def compare_monthly_spending(self, months: int = 3) -> Dict[str, Any]:
        def _impl() -> Dict[str, Any]:
            trends = get_monthly_trends(self.db, self.user_id, months=months)
            pts = [
                {
                    "period": t.label,
                    "income": float(t.income),
                    "expenses": float(t.expenses),
                    "savings": float(t.savings),
                }
                for t in trends
            ]
            delta_str = "N/A"
            if len(pts) >= 2:
                curr, prev = pts[-1]["expenses"], pts[-2]["expenses"]
                diff = curr - prev
                pct = round((diff / prev) * 100.0, 2) if prev > 0 else 0.0
                delta_str = f"{pts[-1]['period']} vs {pts[-2]['period']}: {'+' if diff >= 0 else ''}${diff:,.2f} ({pct:+.1f}%)"
            return {
                "months": pts,
                "latest_comparison": delta_str,
                "summary": f"Compared {len(pts)} months ({delta_str})",
            }
        return self._run_traced("compare_monthly_spending", {"months": months}, _impl)

    def get_budget_status(self, month: Optional[int] = None, year: Optional[int] = None) -> Dict[str, Any]:
        today = date.today()
        mo = month or today.month
        yr = year or today.year
        def _impl() -> Dict[str, Any]:
            bs = get_budget_summary(self.db, self.user_id, mo, yr)
            items = [
                {
                    "category": b.category.name if b.category else "Overall Monthly",
                    "limit": float(b.amount_limit),
                    "spent": float(b.spent_amount),
                    "remaining": float(b.remaining_amount),
                    "utilization_pct": b.utilization_pct,
                    "status": b.status,
                }
                for b in bs.budgets
            ]
            exceeded = [i["category"] for i in items if i["status"] == "exceeded"]
            return {
                "period": f"{yr}-{mo:02d}",
                "total_budgeted": float(bs.total_budgeted),
                "total_spent": float(bs.total_spent),
                "overall_utilization_pct": bs.overall_utilization_pct,
                "exceeded_categories": exceeded,
                "budgets": items,
                "summary": f"{len(items)} budgets ({len(exceeded)} exceeded, overall {bs.overall_utilization_pct:.1f}%)",
            }
        return self._run_traced("get_budget_status", {"month": mo, "year": yr}, _impl)

    def get_expense_forecast(self, horizon_months: int = 3) -> Dict[str, Any]:
        def _impl() -> Dict[str, Any]:
            fc = run_expense_forecast(
                self.db, self.user_id, horizon_months=horizon_months, include_categories=True, persist=False
            )
            future_pts = [
                {
                    "period": p.label,
                    "predicted_amount": float(p.predicted_amount) if p.predicted_amount is not None else None,
                    "confidence_low": float(p.confidence_low) if p.confidence_low is not None else None,
                    "confidence_high": float(p.confidence_high) if p.confidence_high is not None else None,
                }
                for p in fc.timeline
                if p.is_forecast
            ]
            next_val = f"${future_pts[0]['predicted_amount']:,.2f}" if future_pts and future_pts[0]["predicted_amount"] is not None else "Unavailable"
            return {
                "selected_model": fc.selected_model,
                "historical_months_count": fc.historical_months_count,
                "sufficient_data": fc.sufficient_data,
                "limitation_note": fc.data_limitation_note,
                "disclaimer": fc.model_disclaimer,
                "forecasts": future_pts,
                "top_category_forecasts": [
                    {
                        "category": c.category_name,
                        "predicted_next_month": float(c.predicted_next_month),
                        "trend": c.trend_direction,
                    }
                    for c in fc.category_forecasts[:5]
                ],
                "summary": f"Model {fc.selected_model}: next month forecast {next_val}",
            }
        return self._run_traced("get_expense_forecast", {"horizon_months": horizon_months}, _impl)

    def generate_saving_insights(self) -> Dict[str, Any]:
        def _impl() -> Dict[str, Any]:
            ins = generate_financial_insights(self.db, self.user_id)
            return {
                "monthly_summary": ins.monthly_summary_text,
                "insights": [
                    {
                        "title": i.title,
                        "severity": i.severity,
                        "summary": i.summary,
                        "potential_monthly_savings": float(i.potential_monthly_savings) if i.potential_monthly_savings else None,
                    }
                    for i in ins.insights[:6]
                ],
                "recurring_count": len(ins.recurring_expenses),
                "summary": f"Generated {len(ins.insights)} insights and {len(ins.recurring_expenses)} recurring items",
            }
        return self._run_traced("generate_saving_insights", {}, _impl)

    def detect_unusual_spending(self) -> Dict[str, Any]:
        def _impl() -> Dict[str, Any]:
            alerts = detect_unusual_spending(self.db, self.user_id)
            return {
                "alert_count": len(alerts),
                "alerts": [
                    {
                        "date": a.transaction_date.isoformat(),
                        "category": a.category_name,
                        "description": a.description,
                        "amount": float(a.amount),
                        "category_average": float(a.category_average),
                        "z_score": a.z_score,
                        "explanation": a.explanation,
                    }
                    for a in alerts[:5]
                ],
                "summary": f"Detected {len(alerts)} unusual spending transaction(s)",
            }
        return self._run_traced("detect_unusual_spending", {}, _impl)

    def as_langchain_tools(self) -> List[StructuredTool]:
        return [
            StructuredTool.from_function(
                func=self.get_total_balance,
                name="get_total_balance",
                description="Get the user's overall net balance, total all-time income, and total all-time expenses.",
                args_schema=EmptyInput,
            ),
            StructuredTool.from_function(
                func=self.get_monthly_income,
                name="get_monthly_income",
                description="Get the user's monthly income, savings, and savings percentage for a given month and year.",
                args_schema=MonthYearInput,
            ),
            StructuredTool.from_function(
                func=self.get_monthly_expenses,
                name="get_monthly_expenses",
                description="Get the user's total expenses and savings rate for a given month and year.",
                args_schema=MonthYearInput,
            ),
            StructuredTool.from_function(
                func=self.get_expenses_by_category,
                name="get_expenses_by_category",
                description="Get expense breakdown by category (amounts, percentages, counts) for a month and year.",
                args_schema=MonthYearInput,
            ),
            StructuredTool.from_function(
                func=self.get_transaction_history,
                name="get_transaction_history",
                description="Retrieve recent transactions with optional category and type filtering.",
                args_schema=TransactionHistoryInput,
            ),
            StructuredTool.from_function(
                func=self.compare_monthly_spending,
                name="compare_monthly_spending",
                description="Compare income, expenses, and savings across recent months.",
                args_schema=CompareMonthsInput,
            ),
            StructuredTool.from_function(
                func=self.get_budget_status,
                name="get_budget_status",
                description="Check monthly and category budget limits, spent amounts, utilization %, and exceeded categories.",
                args_schema=MonthYearInput,
            ),
            StructuredTool.from_function(
                func=self.get_expense_forecast,
                name="get_expense_forecast",
                description="Get ML-predicted upcoming monthly expenses with confidence intervals and category forecasts.",
                args_schema=ForecastInput,
            ),
            StructuredTool.from_function(
                func=self.generate_saving_insights,
                name="generate_saving_insights",
                description="Generate personalized savings recommendations, overspending alerts, and recurring expense summary.",
                args_schema=EmptyInput,
            ),
            StructuredTool.from_function(
                func=self.detect_unusual_spending,
                name="detect_unusual_spending",
                description="Detect statistically unusual or anomalous expenses compared to historical category averages.",
                args_schema=EmptyInput,
            ),
        ]
