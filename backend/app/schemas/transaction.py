from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.category import CategoryOut


class TransactionBase(BaseModel):
    type: str = Field(pattern="^(income|expense)$")
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    category_id: Optional[UUID] = None
    category_name: Optional[str] = None
    description: str = Field(min_length=1, max_length=255)
    merchant: Optional[str] = Field(default=None, max_length=120)
    transaction_date: date
    is_recurring: bool = False
    recurring_interval: Optional[str] = Field(default=None, pattern="^(weekly|monthly|yearly)$")
    notes: Optional[str] = Field(default=None, max_length=1000)


class TransactionCreate(TransactionBase):
    pass


class TransactionUpdate(BaseModel):
    type: Optional[str] = Field(default=None, pattern="^(income|expense)$")
    amount: Optional[Decimal] = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    category_id: Optional[UUID] = None
    category_name: Optional[str] = None
    description: Optional[str] = Field(default=None, min_length=1, max_length=255)
    merchant: Optional[str] = Field(default=None, max_length=120)
    transaction_date: Optional[date] = None
    is_recurring: Optional[bool] = None
    recurring_interval: Optional[str] = Field(default=None, pattern="^(weekly|monthly|yearly)$")
    notes: Optional[str] = Field(default=None, max_length=1000)


class TransactionOut(BaseModel):
    id: UUID
    user_id: UUID
    category_id: Optional[UUID] = None
    category: Optional[CategoryOut] = None
    type: str
    amount: Decimal
    description: str
    merchant: Optional[str] = None
    transaction_date: date
    is_recurring: bool
    recurring_interval: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PaginatedTransactions(BaseModel):
    items: List[TransactionOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class CSVImportResult(BaseModel):
    imported_count: int
    skipped_count: int
    errors: List[str]
    import_batch_id: str
