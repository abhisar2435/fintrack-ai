from datetime import date
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas.analytics import (
    CategoryBreakdownItem,
    InsightsDashboardResponse,
    MonthlyTrendPoint,
    NotificationOut,
    RecurringExpenseItem,
    SummaryMetrics,
)
from app.services.analytics_service import (
    detect_recurring_expenses,
    generate_financial_insights,
    get_category_breakdown,
    get_monthly_trends,
    get_summary_metrics,
    list_notifications,
    mark_notification_read,
)

router = APIRouter(prefix="/analytics", tags=["Dashboard Analytics & Insights"])


@router.get("/summary", response_model=SummaryMetrics)
def dashboard_summary(
    month: Optional[int] = Query(default=None, ge=1, le=12),
    year: Optional[int] = Query(default=None, ge=2000, le=2100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()
    return get_summary_metrics(db, current_user.id, month or today.month, year or today.year)


@router.get("/trends", response_model=List[MonthlyTrendPoint])
def monthly_trends(
    months: int = Query(default=12, ge=3, le=24),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_monthly_trends(db, current_user.id, months=months)


@router.get("/categories", response_model=List[CategoryBreakdownItem])
def category_breakdown(
    month: Optional[int] = Query(default=None, ge=1, le=12),
    year: Optional[int] = Query(default=None, ge=2000, le=2100),
    type: str = Query(default="expense", pattern="^(income|expense)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()
    return get_category_breakdown(db, current_user.id, month or today.month, year or today.year, type)


@router.get("/recurring", response_model=List[RecurringExpenseItem])
def upcoming_recurring(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return detect_recurring_expenses(db, current_user.id)


@router.get("/insights", response_model=InsightsDashboardResponse)
def financial_insights(
    month: Optional[int] = Query(default=None, ge=1, le=12),
    year: Optional[int] = Query(default=None, ge=2000, le=2100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()
    return generate_financial_insights(db, current_user.id, month or today.month, year or today.year)


@router.get("/notifications", response_model=List[NotificationOut])
def get_notifications(
    unread_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_notifications(db, current_user.id, unread_only=unread_only)


@router.post("/notifications/mark-read")
def read_notifications(
    notification_id: Optional[uuid.UUID] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    count = mark_notification_read(db, current_user.id, notification_id=notification_id)
    return {"marked_read": count}
