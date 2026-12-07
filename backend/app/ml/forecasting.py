from datetime import date
from decimal import Decimal
import math
from typing import List, Optional, Tuple
import uuid

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sqlalchemy.orm import Session, joinedload

from app.ml.preprocessing import build_monthly_expense_series
from app.ml.training import FEATURE_COLS, train_and_evaluate_models
from app.models.forecast import ForecastResult
from app.schemas.forecast import (
    CategoryForecastItem,
    ForecastPoint,
    ForecastResponse,
    ModelMetric,
)


def _advance_month(year: int, month: int, steps: int) -> Tuple[int, int]:
    total = year * 12 + (month - 1) + steps
    return total // 12, (total % 12) + 1


def run_expense_forecast(
    db: Session,
    user_id: uuid.UUID,
    horizon_months: int = 3,
    include_categories: bool = True,
    persist: bool = True,
) -> ForecastResponse:
    monthly_df, cat_df = build_monthly_expense_series(db, user_id)
    n_months = len(monthly_df)

    disclaimer = (
        "Forecasts are statistical estimates based on historical spending patterns and "
        "do not guarantee future expenses. Unexpected one-off purchases or income shifts can alter outcomes."
    )

    if n_months == 0:
        return ForecastResponse(
            selected_model="Insufficient Data",
            historical_months_count=0,
            sufficient_data=False,
            data_limitation_note="No historical expense transactions found. Add expenses across at least 3 months to enable ML forecasting.",
            model_disclaimer=disclaimer,
            models_comparison=[],
            timeline=[],
            category_forecasts=[],
        )

    # Case 1: Insufficient historical data (< 5 months total -> fewer than 3 supervised rows)
    if n_months < 5:
        avg_exp = float(monthly_df["total_expense"].mean())
        std_exp = float(monthly_df["total_expense"].std(ddof=0)) if n_months > 1 else avg_exp * 0.15
        margin = max(std_exp * 1.28, avg_exp * 0.1)

        timeline: List[ForecastPoint] = []
        for _, row in monthly_df.iterrows():
            timeline.append(
                ForecastPoint(
                    year=int(row["year"]),
                    month=int(row["month"]),
                    label=str(row["label"]),
                    actual_amount=Decimal(str(round(float(row["total_expense"]), 2))),
                    predicted_amount=None,
                    is_forecast=False,
                )
            )

        last_yr = int(monthly_df["year"].iloc[-1])
        last_mo = int(monthly_df["month"].iloc[-1])
        for step in range(1, horizon_months + 1):
            f_yr, f_mo = _advance_month(last_yr, last_mo, step)
            low = max(0.0, avg_exp - margin)
            high = avg_exp + margin
            timeline.append(
                ForecastPoint(
                    year=f_yr,
                    month=f_mo,
                    label=f"{f_yr}-{f_mo:02d}",
                    actual_amount=None,
                    predicted_amount=Decimal(str(round(avg_exp, 2))),
                    confidence_low=Decimal(str(round(low, 2))),
                    confidence_high=Decimal(str(round(high, 2))),
                    is_forecast=True,
                )
            )

        cat_forecasts = _forecast_categories(cat_df, last_yr, last_mo) if include_categories else []
        return ForecastResponse(
            selected_model="Historical Moving Average (Fallback)",
            historical_months_count=n_months,
            sufficient_data=False,
            data_limitation_note=(
                f"Only {n_months} month(s) of expense data available. At least 5 months are required to "
                f"train and cross-validate Linear Regression, Random Forest, and XGBoost models; using a simple historical mean baseline."
            ),
            model_disclaimer=disclaimer,
            models_comparison=[
                ModelMetric(
                    model_name="Historical Mean Baseline",
                    mae=None,
                    rmse=None,
                    mape=None,
                    is_selected=True,
                    notes="Fallback baseline when < 5 months of data exist",
                )
            ],
            timeline=timeline,
            category_forecasts=cat_forecasts,
        )

    # Case 2: Full ML model comparison (Linear Regression vs Random Forest vs XGBoost)
    results, best, sup_df = train_and_evaluate_models(monthly_df)

    models_comparison = [
        ModelMetric(
            model_name=r.model_name,
            mae=r.mae,
            rmse=r.rmse,
            mape=r.mape,
            is_selected=(r.model_name == best.model_name),
            notes=r.notes,
        )
        for r in results
    ]

    # Build historical timeline with in-sample fitted values where available
    sup_pred_map = {
        str(sup_df["label"].iloc[i]): float(best.in_sample_preds[i])
        for i in range(len(sup_df))
    }
    timeline = []
    for _, row in monthly_df.iterrows():
        lbl = str(row["label"])
        fitted = sup_pred_map.get(lbl)
        timeline.append(
            ForecastPoint(
                year=int(row["year"]),
                month=int(row["month"]),
                label=lbl,
                actual_amount=Decimal(str(round(float(row["total_expense"]), 2))),
                predicted_amount=Decimal(str(round(fitted, 2))) if fitted is not None else None,
                is_forecast=False,
            )
        )

    # Iterative multi-step forecasting
    history_vals = list(monthly_df["total_expense"].astype(float).values)
    last_time_idx = float(monthly_df["time_idx"].iloc[-1])
    last_yr = int(monthly_df["year"].iloc[-1])
    last_mo = int(monthly_df["month"].iloc[-1])

    saved_next_forecasts: List[Tuple[int, int, float, float, float]] = []
    for step in range(1, horizon_months + 1):
        f_yr, f_mo = _advance_month(last_yr, last_mo, step)
        t_idx = last_time_idx + step
        lag_1 = history_vals[-1]
        lag_2 = history_vals[-2] if len(history_vals) >= 2 else lag_1
        rolling_3 = float(np.mean(history_vals[-3:]))
        x_next = np.array(
            [
                [
                    t_idx,
                    math.sin(2 * np.pi * f_mo / 12.0),
                    math.cos(2 * np.pi * f_mo / 12.0),
                    lag_1,
                    lag_2,
                    rolling_3,
                ]
            ]
        )
        pred_val = max(0.0, float(best.estimator.predict(x_next)[0]))
        # 90% confidence interval widening slightly with forecast horizon
        margin = 1.645 * best.residual_std * math.sqrt(step)
        low_val = max(0.0, pred_val - margin)
        high_val = pred_val + margin

        history_vals.append(pred_val)
        saved_next_forecasts.append((f_yr, f_mo, pred_val, low_val, high_val))

        timeline.append(
            ForecastPoint(
                year=f_yr,
                month=f_mo,
                label=f"{f_yr}-{f_mo:02d}",
                actual_amount=None,
                predicted_amount=Decimal(str(round(pred_val, 2))),
                confidence_low=Decimal(str(round(low_val, 2))),
                confidence_high=Decimal(str(round(high_val, 2))),
                is_forecast=True,
            )
        )

    cat_forecasts = _forecast_categories(cat_df, last_yr, last_mo) if include_categories else []

    if persist and saved_next_forecasts:
        _persist_forecasts(
            db,
            user_id,
            best.model_name,
            best.mae,
            best.rmse,
            best.mape,
            saved_next_forecasts,
            monthly_df,
        )

    return ForecastResponse(
        selected_model=best.model_name,
        historical_months_count=n_months,
        sufficient_data=True,
        data_limitation_note=(
            f"Trained and evaluated on {n_months} months of expense history using walk-forward validation. "
            f"Selected {best.model_name} based on lowest validation RMSE."
        ),
        model_disclaimer=disclaimer,
        models_comparison=models_comparison,
        timeline=timeline,
        category_forecasts=cat_forecasts,
    )


def _forecast_categories(
    cat_df: pd.DataFrame, last_yr: int, last_mo: int
) -> List[CategoryForecastItem]:
    if cat_df.empty:
        return []
    items: List[CategoryForecastItem] = []
    for (cat_id, cat_name, color), group in cat_df.groupby(
        ["category_id", "category_name", "color"], dropna=False
    ):
        g = group.sort_values(["year", "month"]).reset_index(drop=True)
        amounts = g["amount"].astype(float).values
        last_actual = float(amounts[-1])
        if len(amounts) >= 3:
            X = np.arange(len(amounts)).reshape(-1, 1)
            lr = LinearRegression().fit(X, amounts)
            pred = max(0.0, float(lr.predict(np.array([[len(amounts)]]))[0]))
            res_std = float(np.std(amounts - lr.predict(X)))
            model_used = "Linear Trend"
        else:
            pred = float(np.mean(amounts))
            res_std = float(np.std(amounts)) if len(amounts) > 1 else pred * 0.15
            model_used = "Category Mean"

        margin = max(res_std * 1.28, pred * 0.1)
        low = max(0.0, pred - margin)
        high = pred + margin

        if last_actual > 0:
            delta_pct = (pred - last_actual) / last_actual
            direction = "up" if delta_pct > 0.05 else ("down" if delta_pct < -0.05 else "stable")
        else:
            direction = "stable"

        items.append(
            CategoryForecastItem(
                category_id=uuid.UUID(cat_id) if cat_id else None,
                category_name=str(cat_name),
                color=str(color),
                last_month_actual=Decimal(str(round(last_actual, 2))),
                predicted_next_month=Decimal(str(round(pred, 2))),
                confidence_low=Decimal(str(round(low, 2))),
                confidence_high=Decimal(str(round(high, 2))),
                trend_direction=direction,
                model_used=model_used,
            )
        )

    items.sort(key=lambda x: x.predicted_next_month, reverse=True)
    return items


def _persist_forecasts(
    db: Session,
    user_id: uuid.UUID,
    model_name: str,
    mae: Optional[float],
    rmse: Optional[float],
    mape: Optional[float],
    forecasts: List[Tuple[int, int, float, float, float]],
    monthly_df: pd.DataFrame,
) -> None:
    # Backfill actual_amount for any previously saved forecasts whose month now has actuals
    actual_lookup = {
        (int(r["year"]), int(r["month"])): Decimal(str(round(float(r["total_expense"]), 2)))
        for _, r in monthly_df.iterrows()
    }
    past_saved = (
        db.query(ForecastResult)
        .filter(ForecastResult.user_id == user_id, ForecastResult.category_id.is_(None))
        .all()
    )
    for rec in past_saved:
        key = (rec.target_year, rec.target_month)
        if key in actual_lookup:
            rec.actual_amount = actual_lookup[key]

    for yr, mo, pred, low, high in forecasts:
        existing = (
            db.query(ForecastResult)
            .filter(
                ForecastResult.user_id == user_id,
                ForecastResult.category_id.is_(None),
                ForecastResult.target_year == yr,
                ForecastResult.target_month == mo,
            )
            .first()
        )
        if existing:
            existing.model_name = model_name
            existing.predicted_amount = Decimal(str(round(pred, 2)))
            existing.confidence_low = Decimal(str(round(low, 2)))
            existing.confidence_high = Decimal(str(round(high, 2)))
            existing.mae = mae
            existing.rmse = rmse
            existing.mape = mape
        else:
            db.add(
                ForecastResult(
                    user_id=user_id,
                    category_id=None,
                    target_month=mo,
                    target_year=yr,
                    model_name=model_name,
                    predicted_amount=Decimal(str(round(pred, 2))),
                    confidence_low=Decimal(str(round(low, 2))),
                    confidence_high=Decimal(str(round(high, 2))),
                    mae=mae,
                    rmse=rmse,
                    mape=mape,
                )
            )
    db.commit()


def list_saved_forecasts(db: Session, user_id: uuid.UUID) -> List[ForecastResult]:
    return (
        db.query(ForecastResult)
        .options(joinedload(ForecastResult.category))
        .filter(ForecastResult.user_id == user_id)
        .order_by(ForecastResult.target_year.desc(), ForecastResult.target_month.desc())
        .limit(24)
        .all()
    )
