import csv
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import io
import math
from typing import List, Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy import asc, desc, func, or_
from sqlalchemy.orm import Session, joinedload

from app.models.category import Category
from app.models.transaction import Transaction
from app.schemas.transaction import (
    CSVImportResult,
    PaginatedTransactions,
    TransactionCreate,
    TransactionUpdate,
)
from app.services.seed_service import ensure_default_categories


def list_categories(db: Session, user_id: uuid.UUID) -> List[Category]:
    ensure_default_categories(db)
    return (
        db.query(Category)
        .filter(or_(Category.user_id.is_(None), Category.user_id == user_id))
        .order_by(Category.is_default.desc(), Category.name.asc())
        .all()
    )


def _resolve_category(
    db: Session,
    user_id: uuid.UUID,
    category_id: Optional[uuid.UUID],
    category_name: Optional[str],
    tx_type: str,
) -> Optional[Category]:
    ensure_default_categories(db)
    if category_id:
        cat = (
            db.query(Category)
            .filter(
                Category.id == category_id,
                or_(Category.user_id.is_(None), Category.user_id == user_id),
            )
            .first()
        )
        if not cat:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")
        return cat

    if category_name:
        clean = category_name.strip().lower()
        cat = (
            db.query(Category)
            .filter(
                or_(Category.user_id.is_(None), Category.user_id == user_id),
                or_(func.lower(Category.name) == clean, func.lower(Category.slug) == clean),
            )
            .first()
        )
        if cat:
            return cat

    # Default fallback category
    fallback_slug = "salary" if tx_type == "income" else "other"
    return (
        db.query(Category)
        .filter(Category.user_id.is_(None), Category.slug == fallback_slug)
        .first()
    )


def list_transactions(
    db: Session,
    user_id: uuid.UUID,
    search: Optional[str] = None,
    category_id: Optional[uuid.UUID] = None,
    tx_type: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    sort_by: str = "transaction_date",
    sort_order: str = "desc",
    page: int = 1,
    page_size: int = 20,
) -> PaginatedTransactions:
    query = (
        db.query(Transaction)
        .options(joinedload(Transaction.category))
        .filter(Transaction.user_id == user_id)
    )

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Transaction.description.ilike(term),
                Transaction.merchant.ilike(term),
                Transaction.notes.ilike(term),
            )
        )
    if category_id:
        query = query.filter(Transaction.category_id == category_id)
    if tx_type in ("income", "expense"):
        query = query.filter(Transaction.type == tx_type)
    if start_date:
        query = query.filter(Transaction.transaction_date >= start_date)
    if end_date:
        query = query.filter(Transaction.transaction_date <= end_date)

    total = query.count()

    sort_col_map = {
        "transaction_date": Transaction.transaction_date,
        "amount": Transaction.amount,
        "created_at": Transaction.created_at,
        "description": Transaction.description,
    }
    sort_col = sort_col_map.get(sort_by, Transaction.transaction_date)
    order_fn = asc if sort_order.lower() == "asc" else desc

    offset = (page - 1) * page_size
    items = (
        query.order_by(order_fn(sort_col), desc(Transaction.created_at))
        .offset(offset)
        .limit(page_size)
        .all()
    )
    total_pages = max(1, math.ceil(total / page_size))
    return PaginatedTransactions(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def create_transaction(
    db: Session, user_id: uuid.UUID, payload: TransactionCreate
) -> Transaction:
    category = _resolve_category(
        db, user_id, payload.category_id, payload.category_name, payload.type
    )
    tx = Transaction(
        user_id=user_id,
        category_id=category.id if category else None,
        type=payload.type,
        amount=payload.amount,
        description=payload.description.strip(),
        merchant=payload.merchant.strip() if payload.merchant else None,
        transaction_date=payload.transaction_date,
        is_recurring=payload.is_recurring,
        recurring_interval=payload.recurring_interval if payload.is_recurring else None,
        notes=payload.notes,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return (
        db.query(Transaction)
        .options(joinedload(Transaction.category))
        .filter(Transaction.id == tx.id)
        .first()
    )


def update_transaction(
    db: Session, user_id: uuid.UUID, transaction_id: uuid.UUID, payload: TransactionUpdate
) -> Transaction:
    tx = (
        db.query(Transaction)
        .filter(Transaction.id == transaction_id, Transaction.user_id == user_id)
        .first()
    )
    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found.")

    if payload.type is not None:
        tx.type = payload.type
    if payload.amount is not None:
        tx.amount = payload.amount
    if payload.category_id is not None or payload.category_name is not None:
        cat = _resolve_category(db, user_id, payload.category_id, payload.category_name, tx.type)
        tx.category_id = cat.id if cat else None
    if payload.description is not None:
        tx.description = payload.description.strip()
    if payload.merchant is not None:
        tx.merchant = payload.merchant.strip() or None
    if payload.transaction_date is not None:
        tx.transaction_date = payload.transaction_date
    if payload.is_recurring is not None:
        tx.is_recurring = payload.is_recurring
        if not payload.is_recurring:
            tx.recurring_interval = None
    if payload.recurring_interval is not None:
        tx.recurring_interval = payload.recurring_interval
    if payload.notes is not None:
        tx.notes = payload.notes

    db.commit()
    return (
        db.query(Transaction)
        .options(joinedload(Transaction.category))
        .filter(Transaction.id == tx.id)
        .first()
    )


def delete_transaction(db: Session, user_id: uuid.UUID, transaction_id: uuid.UUID) -> None:
    tx = (
        db.query(Transaction)
        .filter(Transaction.id == transaction_id, Transaction.user_id == user_id)
        .first()
    )
    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found.")
    db.delete(tx)
    db.commit()


def import_transactions_csv(
    db: Session, user_id: uuid.UUID, csv_bytes: bytes
) -> CSVImportResult:
    ensure_default_categories(db)
    try:
        text = csv_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = csv_bytes.decode("latin-1")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="CSV file is empty or invalid.")

    # Normalize column headers
    batch_id = f"csv_{uuid.uuid4().hex[:12]}"
    imported = 0
    skipped = 0
    errors: List[str] = []

    for row_num, raw_row in enumerate(reader, start=2):
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in raw_row.items()}
        try:
            raw_date = row.get("date") or row.get("transaction_date")
            if not raw_date:
                raise ValueError("Missing 'date' column value")
            parsed_date = _parse_flexible_date(raw_date)

            raw_amount = (row.get("amount") or "").replace("$", "").replace(",", "")
            if not raw_amount:
                raise ValueError("Missing 'amount' column value")
            amount = Decimal(raw_amount)

            raw_type = (row.get("type") or "").lower()
            if raw_type not in ("income", "expense"):
                if amount < 0:
                    tx_type = "expense"
                    amount = abs(amount)
                else:
                    tx_type = "expense"
            else:
                tx_type = raw_type
                amount = abs(amount)

            if amount <= 0:
                raise ValueError("Amount must be greater than zero")

            description = row.get("description") or row.get("title") or row.get("memo") or "Imported Transaction"
            merchant = row.get("merchant") or None
            cat_name = row.get("category") or row.get("category_name") or None
            cat = _resolve_category(db, user_id, None, cat_name, tx_type)

            is_rec = (row.get("is_recurring") or "").lower() in ("true", "1", "yes")
            rec_int = row.get("recurring_interval") or ("monthly" if is_rec else None)
            if rec_int not in ("weekly", "monthly", "yearly"):
                rec_int = None

            db.add(
                Transaction(
                    user_id=user_id,
                    category_id=cat.id if cat else None,
                    type=tx_type,
                    amount=amount.quantize(Decimal("0.01")),
                    description=description[:255],
                    merchant=merchant[:120] if merchant else None,
                    transaction_date=parsed_date,
                    is_recurring=is_rec,
                    recurring_interval=rec_int if is_rec else None,
                    notes=row.get("notes") or None,
                    import_batch_id=batch_id,
                )
            )
            imported += 1
        except (ValueError, InvalidOperation) as exc:
            skipped += 1
            if len(errors) < 20:
                errors.append(f"Row {row_num}: {str(exc)}")

    if imported > 0:
        db.commit()

    return CSVImportResult(
        imported_count=imported,
        skipped_count=skipped,
        errors=errors,
        import_batch_id=batch_id,
    )


def _parse_flexible_date(value: str) -> date:
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unrecognized date format: '{value}'. Use YYYY-MM-DD.")
