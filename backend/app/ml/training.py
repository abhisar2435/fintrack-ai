from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from xgboost import XGBRegressor

from app.ml.evaluation import compute_mae, compute_mape, compute_rmse
from app.ml.preprocessing import create_supervised_features


FEATURE_COLS = ["time_idx", "month_sin", "month_cos", "lag_1", "lag_2", "rolling_3"]


@dataclass
class TrainedModelResult:
    model_name: str
    estimator: Any
    mae: Optional[float]
    rmse: Optional[float]
    mape: Optional[float]
    residual_std: float
    in_sample_preds: np.ndarray
    notes: str


def _build_models() -> Dict[str, Tuple[Any, str]]:
    return {
        "Linear Regression": (
            LinearRegression(),
            "Baseline linear trend with seasonal sin/cos & lag features",
        ),
        "Random Forest": (
            RandomForestRegressor(n_estimators=120, max_depth=5, random_state=42),
            "Non-linear ensemble capturing category/seasonal interactions",
        ),
        "XGBoost": (
            XGBRegressor(
                n_estimators=100,
                max_depth=3,
                learning_rate=0.08,
                subsample=0.9,
                random_state=42,
                verbosity=0,
            ),
            "Gradient boosted decision trees tuned for small tabular series",
        ),
    }


def train_and_evaluate_models(
    monthly_df: pd.DataFrame,
) -> Tuple[List[TrainedModelResult], TrainedModelResult, pd.DataFrame]:
    """
    Trains baseline Linear Regression, Random Forest, and XGBoost on supervised monthly features.
    Uses expanding-window walk-forward validation on the last min(3, n//3) samples when enough data exists.
    """
    sup_df = create_supervised_features(monthly_df)
    X = sup_df[FEATURE_COLS].values
    y = sup_df["total_expense"].values
    n = len(sup_df)

    val_size = min(3, max(1, n // 3)) if n >= 4 else 0
    results: List[TrainedModelResult] = []

    for name, (proto_model, note) in _build_models().items():
        if val_size >= 1:
            split = n - val_size
            X_train, y_train = X[:split], y[:split]
            X_val, y_val = X[split:], y[split:]

            val_model = _clone_fresh(name)
            val_model.fit(X_train, y_train)
            val_preds = np.maximum(0.0, val_model.predict(X_val))

            mae = round(compute_mae(y_val, val_preds), 2)
            rmse = round(compute_rmse(y_val, val_preds), 2)
            mape = compute_mape(y_val, val_preds)
            res_std = float(np.std(y_val - val_preds)) if len(y_val) > 1 else float(abs(y_val[0] - val_preds[0]))
        else:
            mae, rmse, mape = None, None, None
            res_std = float(np.std(y)) if len(y) > 1 else 0.0

        # Refit on full supervised dataset for future forecasting
        full_model = _clone_fresh(name)
        full_model.fit(X, y)
        in_sample_preds = np.maximum(0.0, full_model.predict(X))
        if res_std <= 0.0:
            res_std = float(np.std(y - in_sample_preds)) if len(y) > 1 else float(np.mean(y) * 0.1)

        results.append(
            TrainedModelResult(
                model_name=name,
                estimator=full_model,
                mae=mae,
                rmse=rmse,
                mape=mape,
                residual_std=max(res_std, float(np.mean(y) * 0.05)),
                in_sample_preds=in_sample_preds,
                notes=note,
            )
        )

    # Select model with lowest validation RMSE (fallback to Linear Regression if tied/none)
    valid_scored = [r for r in results if r.rmse is not None]
    best = min(valid_scored, key=lambda r: r.rmse) if valid_scored else results[0]
    return results, best, sup_df


def _clone_fresh(name: str) -> Any:
    models = _build_models()
    return models[name][0]
