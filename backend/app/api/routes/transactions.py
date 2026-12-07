from datetime import date
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas.category import CategoryCreate, CategoryOut
from app.schemas.transaction import (
    CSVImportResult,
    PaginatedTransactions,
    TransactionCreate,
    TransactionOut,
    TransactionUpdate,
)
from app.services.budget_service import evaluate_budget_alerts
from app.services.transaction_service import (
    create_transaction,
    delete_transaction,
    import_transactions_csv,
    list_categories,
    list_transactions,
    update_transaction,
)
from app.models.category import Category

router = APIRouter(prefix="/transactions", tags=["Transactions & Categories"])


@router.get("/categories", response_model=List[CategoryOut])
def get_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_categories(db, current_user.id)


@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def add_custom_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    slug = payload.name.lower().strip().replace(" ", "-")
    cat = Category(
        user_id=current_user.id,
        name=payload.name.strip(),
        slug=slug,
        type=payload.type,
        icon=payload.icon,
        color=payload.color,
        is_default=False,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@router.get("", response_model=PaginatedTransactions)
def get_transactions(
    search: Optional[str] = None,
    category_id: Optional[uuid.UUID] = None,
    type: Optional[str] = Query(default=None, pattern="^(income|expense)$"),
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    sort_by: str = Query(default="transaction_date"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_transactions(
        db=db,
        user_id=current_user.id,
        search=search,
        category_id=category_id,
        tx_type=type,
        start_date=start_date,
        end_date=end_date,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
def add_transaction(
    payload: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tx = create_transaction(db, current_user.id, payload)
    if tx.type == "expense":
        evaluate_budget_alerts(db, current_user.id, tx.transaction_date.month, tx.transaction_date.year)
    return tx


@router.put("/{transaction_id}", response_model=TransactionOut)
def edit_transaction(
    transaction_id: uuid.UUID,
    payload: TransactionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tx = update_transaction(db, current_user.id, transaction_id, payload)
    if tx.type == "expense":
        evaluate_budget_alerts(db, current_user.id, tx.transaction_date.month, tx.transaction_date.year)
    return tx


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_transaction(
    transaction_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    delete_transaction(db, current_user.id, transaction_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/import-csv", response_model=CSVImportResult)
async def import_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    content = await file.read()
    return import_transactions_csv(db, current_user.id, content)
