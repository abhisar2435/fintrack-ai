from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ForecastRequest(BaseModel):
    horizon_months: int = Field(default=3, ge=1, le=6)
    include_categories: bool = True


class ModelMetric(BaseModel):
    model_name: str
    mae: Optional[float] = None
    rmse: Optional[float] = None
    mape: Optional[float] = None
    is_selected: bool = False
    notes: str = ""


class ForecastPoint(BaseModel):
    year: int
    month: int
    label: str
    actual_amount: Optional[Decimal] = None
    predicted_amount: Optional[Decimal] = None
    confidence_low: Optional[Decimal] = None
    confidence_high: Optional[Decimal] = None
    is_forecast: bool = False


class CategoryForecastItem(BaseModel):
    category_id: Optional[UUID] = None
    category_name: str
    color: str
    last_month_actual: Decimal
    predicted_next_month: Decimal
    confidence_low: Decimal
    confidence_high: Decimal
    trend_direction: str  # up | down | stable
    model_used: str


class ForecastResponse(BaseModel):
    selected_model: str
    historical_months_count: int
    sufficient_data: bool
    data_limitation_note: str
    model_disclaimer: str
    models_comparison: List[ModelMetric]
    timeline: List[ForecastPoint]
    category_forecasts: List[CategoryForecastItem]


class SavedForecastOut(BaseModel):
    id: UUID
    category_id: Optional[UUID] = None
    category_name: Optional[str] = None
    target_month: int
    target_year: int
    model_name: str
    predicted_amount: Decimal
    confidence_low: Optional[Decimal] = None
    confidence_high: Optional[Decimal] = None
    actual_amount: Optional[Decimal] = None
    mae: Optional[float] = None
    rmse: Optional[float] = None
    mape: Optional[float] = None
    created_at: datetime

    model_config = {"from_attributes": True}
