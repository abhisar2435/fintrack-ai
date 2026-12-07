from datetime import date
from typing import Dict, List, Tuple
import uuid

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session, joinedload

from app.models.transaction import Transaction


def build_monthly_expense_series(
    db: Session, user_id: uuid.UUID
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Returns:
        monthly_df: columns ['year', 'month', 'label', 'total_expense', 'time_idx', 'month_sin', 'month_cos']
        category_df: columns ['year', 'month', 'category_id', 'category_name', 'color', 'amount']
    """
    txs = (
        db.query(Transaction)
        .options(joinedload(Transaction.category))
        .filter(Transaction.user_id == user_id, Transaction.type == "expense")
        .order_by(Transaction.transaction_date.asc())
        .all()
    )
    if not txs:
        return pd.DataFrame(), pd.DataFrame()

    rows = []
    for tx in txs:
        rows.append(
            {
                "year": tx.transaction_date.year,
                "month": tx.transaction_date.month,
                "category_id": str(tx.category_id) if tx.category_id else None,
                "category_name": tx.category.name if tx.category else "Other",
                "color": tx.category.color if tx.category else "#64748b",
                "amount": float(tx.amount),
            }
        )

    raw_df = pd.DataFrame(rows)

    # Build continuous monthly calendar from first transaction month to current month
    first_year, first_month = int(raw_df["year"].iloc[0]), int(raw_df["month"].iloc[0])
    today = date.today()
    months_grid: List[Tuple[int, int]] = []
    yr, mo = first_year, first_month
    while (yr, mo) <= (today.year, today.month):
        months_grid.append((yr, mo))
        mo += 1
        if mo > 12:
            mo = 1
            yr += 1

    monthly_agg = (
        raw_df.groupby(["year", "month"], as_index=False)["amount"]
        .sum()
        .rename(columns={"amount": "total_expense"})
    )
    grid_df = pd.DataFrame(months_grid, columns=["year", "month"])
    monthly_df = grid_df.merge(monthly_agg, on=["year", "month"], how="left").fillna(
        {"total_expense": 0.0}
    )
    monthly_df["label"] = monthly_df.apply(
        lambda r: f"{int(r['year'])}-{int(r['month']):02d}", axis=1
    )
    monthly_df["time_idx"] = np.arange(len(monthly_df), dtype=float)
    monthly_df["month_sin"] = np.sin(2 * np.pi * monthly_df["month"] / 12.0)
    monthly_df["month_cos"] = np.cos(2 * np.pi * monthly_df["month"] / 12.0)

    cat_df = (
        raw_df.groupby(
            ["year", "month", "category_id", "category_name", "color"],
            as_index=False,
            dropna=False,
        )["amount"]
        .sum()
    )
    return monthly_df, cat_df


def create_supervised_features(monthly_df: pd.DataFrame) -> pd.DataFrame:
    df = monthly_df.copy()
    df["lag_1"] = df["total_expense"].shift(1)
    df["lag_2"] = df["total_expense"].shift(2)
    df["rolling_3"] = df["total_expense"].rolling(window=3, min_periods=1).mean().shift(1)
    return df.dropna().reset_index(drop=True)
