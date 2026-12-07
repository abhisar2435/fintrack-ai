from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.connection import get_db
from app.ml.forecasting import list_saved_forecasts, run_expense_forecast
from app.models.user import User
from app.schemas.forecast import ForecastRequest, ForecastResponse, SavedForecastOut

router = APIRouter(prefix="/forecasts", tags=["ML Expense Forecasting"])


@router.post("/generate", response_model=ForecastResponse)
def generate_forecast(
    payload: ForecastRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return run_expense_forecast(
        db=db,
        user_id=current_user.id,
        horizon_months=payload.horizon_months,
        include_categories=payload.include_categories,
        persist=True,
    )


@router.get("", response_model=ForecastResponse)
def get_forecast(
    horizon_months: int = Query(default=3, ge=1, le=6),
    include_categories: bool = True,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return run_expense_forecast(
        db=db,
        user_id=current_user.id,
        horizon_months=horizon_months,
        include_categories=include_categories,
        persist=True,
    )


@router.get("/history", response_model=List[SavedForecastOut])
def get_saved_forecasts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = list_saved_forecasts(db, current_user.id)
    out = []
    for r in rows:
        out.append(
            SavedForecastOut(
                id=r.id,
                category_id=r.category_id,
                category_name=r.category.name if r.category else "Total Expenses",
                target_month=r.target_month,
                target_year=r.target_year,
                model_name=r.model_name,
                predicted_amount=r.predicted_amount,
                confidence_low=r.confidence_low,
                confidence_high=r.confidence_high,
                actual_amount=r.actual_amount,
                mae=r.mae,
                rmse=r.rmse,
                mape=r.mape,
                created_at=r.created_at,
            )
        )
    return out
