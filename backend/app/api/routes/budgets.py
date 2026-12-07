from datetime import date
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.connection import get_db
from app.models.user import User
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
from app.services.budget_service import (
    create_goal,
    create_or_upsert_budget,
    delete_budget,
    delete_goal,
    get_budget_history,
    get_budget_summary,
    list_goals,
    update_budget,
    update_goal,
)

router = APIRouter(prefix="/budgets", tags=["Budgets & Financial Goals"])


@router.get("", response_model=BudgetSummaryResponse)
def get_budgets(
    month: Optional[int] = Query(default=None, ge=1, le=12),
    year: Optional[int] = Query(default=None, ge=2000, le=2100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()
    return get_budget_summary(db, current_user.id, month or today.month, year or today.year)


@router.post("", response_model=BudgetOut, status_code=status.HTTP_201_CREATED)
def upsert_budget(
    payload: BudgetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_or_upsert_budget(db, current_user.id, payload)


@router.put("/{budget_id}", response_model=BudgetOut)
def edit_budget(
    budget_id: uuid.UUID,
    payload: BudgetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_budget(db, current_user.id, budget_id, payload)


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_budget(
    budget_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    delete_budget(db, current_user.id, budget_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/history", response_model=List[BudgetHistoryItem])
def budget_history(
    months: int = Query(default=6, ge=2, le=12),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_budget_history(db, current_user.id, months=months)


@router.get("/goals", response_model=List[FinancialGoalOut])
def get_goals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_goals(db, current_user.id)


@router.post("/goals", response_model=FinancialGoalOut, status_code=status.HTTP_201_CREATED)
def add_goal(
    payload: FinancialGoalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_goal(db, current_user.id, payload)


@router.put("/goals/{goal_id}", response_model=FinancialGoalOut)
def edit_goal(
    goal_id: uuid.UUID,
    payload: FinancialGoalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_goal(db, current_user.id, goal_id, payload)


@router.delete("/goals/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_goal(
    goal_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    delete_goal(db, current_user.id, goal_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
