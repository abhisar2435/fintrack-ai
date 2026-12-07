from datetime import date
from decimal import Decimal
from typing import List, Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy import extract, func
from sqlalchemy.orm import Session, joinedload

from app.models.budget import Budget
from app.models.category import Category
from app.models.goal import FinancialGoal
from app.models.notification import Notification
from app.models.transaction import Transaction
from app.schemas.budget import (
    BudgetCreate,
    BudgetHistoryItem,
    BudgetOut,
    BudgetSummaryResponse,
    BudgetUpdate,
    FinancialGoalCreate,
    FinancialGoalOut,
    FinancialGoalUpdate,
)


def _compute_spent_for_budget(
    db: Session,
    user_id: uuid.UUID,
    category_id: Optional[uuid.UUID],
    month: int,
    year: int,
) -> Decimal:
    q = db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
        Transaction.user_id == user_id,
        Transaction.type == "expense",
        extract("year", Transaction.transaction_date) == year,
        extract("month", Transaction.transaction_date) == month,
    )
    if category_id is not None:
        q = q.filter(Transaction.category_id == category_id)
    val = q.scalar() or Decimal("0.00")
    return Decimal(str(val)).quantize(Decimal("0.01"))


def _to_budget_out(db: Session, budget: Budget) -> BudgetOut:
    spent = _compute_spent_for_budget(
        db, budget.user_id, budget.category_id, budget.month, budget.year
    )
    limit_amt = Decimal(str(budget.amount_limit))
    remaining = max(Decimal("0.00"), limit_amt - spent)
    utilization = round(float(spent / limit_amt) * 100.0, 2) if limit_amt > 0 else 0.0
    if utilization >= 100.0:
        b_status = "exceeded"
    elif utilization >= float(budget.alert_threshold_pct):
        b_status = "approaching_limit"
    else:
        b_status = "on_track"

    return BudgetOut(
        id=budget.id,
        category_id=budget.category_id,
        category=budget.category,
        month=budget.month,
        year=budget.year,
        amount_limit=limit_amt,
        alert_threshold_pct=budget.alert_threshold_pct,
        spent_amount=spent,
        remaining_amount=remaining,
        utilization_pct=utilization,
        status=b_status,
        created_at=budget.created_at,
        updated_at=budget.updated_at,
    )


def evaluate_budget_alerts(db: Session, user_id: uuid.UUID, month: int, year: int) -> None:
    budgets = (
        db.query(Budget)
        .options(joinedload(Budget.category))
        .filter(Budget.user_id == user_id, Budget.month == month, Budget.year == year)
        .all()
    )
    for b in budgets:
        out = _to_budget_out(db, b)
        label = b.category.name if b.category else "Overall Monthly"
        if out.status in ("exceeded", "approaching_limit"):
            notif_type = "budget_exceeded" if out.status == "exceeded" else "budget_warning"
            severity = "critical" if out.status == "exceeded" else "warning"
            entity_key = f"{b.id}_{month}_{year}_{notif_type}"
            existing = (
                db.query(Notification)
                .filter(
                    Notification.user_id == user_id,
                    Notification.related_entity_id == entity_key,
                )
                .first()
            )
            if not existing:
                title = (
                    f"{label} budget exceeded"
                    if out.status == "exceeded"
                    else f"{label} budget approaching limit"
                )
                message = (
                    f"{label} spending for {year}-{month:02d} is {out.spent_amount:.2f} "
                    f"({out.utilization_pct:.1f}% of {out.amount_limit:.2f} limit)."
                )
                db.add(
                    Notification(
                        user_id=user_id,
                        type=notif_type,
                        title=title,
                        message=message,
                        severity=severity,
                        related_entity_type="budget",
                        related_entity_id=entity_key,
                    )
                )
    db.commit()


def get_budget_summary(
    db: Session, user_id: uuid.UUID, month: int, year: int
) -> BudgetSummaryResponse:
    budgets = (
        db.query(Budget)
        .options(joinedload(Budget.category))
        .filter(Budget.user_id == user_id, Budget.month == month, Budget.year == year)
        .all()
    )
    out_list = [_to_budget_out(db, b) for b in budgets]
    # Sort overall budget first, then alphabetical by category
    out_list.sort(key=lambda x: (0 if x.category_id is None else 1, x.category.name if x.category else ""))

    overall = next((b for b in out_list if b.category_id is None), None)
    if overall:
        total_budgeted = overall.amount_limit
        total_spent = overall.spent_amount
    else:
        total_budgeted = sum((b.amount_limit for b in out_list), Decimal("0.00"))
        total_spent = _compute_spent_for_budget(db, user_id, None, month, year)

    overall_util = (
        round(float(total_spent / total_budgeted) * 100.0, 2) if total_budgeted > 0 else 0.0
    )
    return BudgetSummaryResponse(
        month=month,
        year=year,
        total_budgeted=total_budgeted,
        total_spent=total_spent,
        overall_utilization_pct=overall_util,
        budgets=out_list,
    )


def create_or_upsert_budget(
    db: Session, user_id: uuid.UUID, payload: BudgetCreate
) -> BudgetOut:
    if payload.category_id:
        cat = db.query(Category).filter(Category.id == payload.category_id).first()
        if not cat:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")

    q = db.query(Budget).filter(
        Budget.user_id == user_id,
        Budget.month == payload.month,
        Budget.year == payload.year,
    )
    if payload.category_id is None:
        q = q.filter(Budget.category_id.is_(None))
    else:
        q = q.filter(Budget.category_id == payload.category_id)

    existing = q.first()
    if existing:
        existing.amount_limit = payload.amount_limit
        existing.alert_threshold_pct = payload.alert_threshold_pct
        db.commit()
        db.refresh(existing)
        budget = existing
    else:
        budget = Budget(
            user_id=user_id,
            category_id=payload.category_id,
            month=payload.month,
            year=payload.year,
            amount_limit=payload.amount_limit,
            alert_threshold_pct=payload.alert_threshold_pct,
        )
        db.add(budget)
        db.commit()
        db.refresh(budget)

    evaluate_budget_alerts(db, user_id, payload.month, payload.year)
    loaded = (
        db.query(Budget)
        .options(joinedload(Budget.category))
        .filter(Budget.id == budget.id)
        .first()
    )
    return _to_budget_out(db, loaded)


def update_budget(
    db: Session, user_id: uuid.UUID, budget_id: uuid.UUID, payload: BudgetUpdate
) -> BudgetOut:
    budget = db.query(Budget).filter(Budget.id == budget_id, Budget.user_id == user_id).first()
    if not budget:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budget not found.")
    if payload.amount_limit is not None:
        budget.amount_limit = payload.amount_limit
    if payload.alert_threshold_pct is not None:
        budget.alert_threshold_pct = payload.alert_threshold_pct
    db.commit()
    evaluate_budget_alerts(db, user_id, budget.month, budget.year)
    loaded = (
        db.query(Budget)
        .options(joinedload(Budget.category))
        .filter(Budget.id == budget.id)
        .first()
    )
    return _to_budget_out(db, loaded)


def delete_budget(db: Session, user_id: uuid.UUID, budget_id: uuid.UUID) -> None:
    budget = db.query(Budget).filter(Budget.id == budget_id, Budget.user_id == user_id).first()
    if not budget:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budget not found.")
    db.delete(budget)
    db.commit()


def get_budget_history(db: Session, user_id: uuid.UUID, months: int = 6) -> List[BudgetHistoryItem]:
    today = date.today()
    history: List[BudgetHistoryItem] = []
    for back in range(months - 1, -1, -1):
        total_m = today.year * 12 + (today.month - 1) - back
        yr = total_m // 12
        mo = (total_m % 12) + 1
        summary = get_budget_summary(db, user_id, mo, yr)
        history.append(
            BudgetHistoryItem(
                month=mo,
                year=yr,
                label=f"{yr}-{mo:02d}",
                planned=summary.total_budgeted,
                actual=summary.total_spent,
                utilization_pct=summary.overall_utilization_pct,
            )
        )
    return history


# Financial Goals CRUD
def list_goals(db: Session, user_id: uuid.UUID) -> List[FinancialGoalOut]:
    goals = (
        db.query(FinancialGoal)
        .filter(FinancialGoal.user_id == user_id)
        .order_by(FinancialGoal.created_at.desc())
        .all()
    )
    return [_to_goal_out(g) for g in goals]


def create_goal(
    db: Session, user_id: uuid.UUID, payload: FinancialGoalCreate
) -> FinancialGoalOut:
    goal_status = "completed" if payload.current_amount >= payload.target_amount else "active"
    goal = FinancialGoal(
        user_id=user_id,
        title=payload.title.strip(),
        target_amount=payload.target_amount,
        current_amount=payload.current_amount,
        target_date=payload.target_date,
        category=payload.category.strip(),
        status=goal_status,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return _to_goal_out(goal)


def update_goal(
    db: Session, user_id: uuid.UUID, goal_id: uuid.UUID, payload: FinancialGoalUpdate
) -> FinancialGoalOut:
    goal = (
        db.query(FinancialGoal)
        .filter(FinancialGoal.id == goal_id, FinancialGoal.user_id == user_id)
        .first()
    )
    if not goal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found.")
    for field in ("title", "target_amount", "current_amount", "target_date", "category", "status"):
        val = getattr(payload, field)
        if val is not None:
            setattr(goal, field, val)
    if goal.current_amount >= goal.target_amount and payload.status is None:
        goal.status = "completed"
    db.commit()
    db.refresh(goal)
    return _to_goal_out(goal)


def delete_goal(db: Session, user_id: uuid.UUID, goal_id: uuid.UUID) -> None:
    goal = (
        db.query(FinancialGoal)
        .filter(FinancialGoal.id == goal_id, FinancialGoal.user_id == user_id)
        .first()
    )
    if not goal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found.")
    db.delete(goal)
    db.commit()


def _to_goal_out(goal: FinancialGoal) -> FinancialGoalOut:
    pct = (
        min(100.0, round(float(goal.current_amount / goal.target_amount) * 100.0, 2))
        if goal.target_amount > 0
        else 0.0
    )
    return FinancialGoalOut(
        id=goal.id,
        title=goal.title,
        target_amount=goal.target_amount,
        current_amount=goal.current_amount,
        target_date=goal.target_date,
        category=goal.category,
        status=goal.status,
        progress_pct=pct,
        created_at=goal.created_at,
    )
