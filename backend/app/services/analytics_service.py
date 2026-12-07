from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
import math
from typing import Dict, List, Optional, Tuple
import uuid

from sqlalchemy import extract, func
from sqlalchemy.orm import Session, joinedload

from app.models.category import Category
from app.models.notification import Notification
from app.models.transaction import Transaction
from app.schemas.analytics import (
    CategoryBreakdownItem,
    FinancialInsightItem,
    InsightsDashboardResponse,
    MonthlyTrendPoint,
    RecurringExpenseItem,
    SummaryMetrics,
    UnusualSpendingAlert,
)
from app.services.budget_service import get_budget_summary


def _shift_month(year: int, month: int, back: int) -> Tuple[int, int]:
    total = year * 12 + (month - 1) - back
    return total // 12, (total % 12) + 1


def _next_expected_date(last_dt: date, interval: str) -> date:
    if interval == "weekly":
        return last_dt + timedelta(days=7)
    if interval == "yearly":
        try:
            return date(last_dt.year + 1, last_dt.month, last_dt.day)
        except ValueError:
            return last_dt + timedelta(days=365)
    # monthly
    mo = last_dt.month + 1
    yr = last_dt.year
    if mo > 12:
        mo = 1
        yr += 1
    day = min(last_dt.day, 28)
    return date(yr, mo, day)


def _sum_transactions(
    db: Session,
    user_id: uuid.UUID,
    tx_type: str,
    year: Optional[int] = None,
    month: Optional[int] = None,
) -> Decimal:
    q = db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
        Transaction.user_id == user_id,
        Transaction.type == tx_type,
    )
    if year is not None:
        q = q.filter(extract("year", Transaction.transaction_date) == year)
    if month is not None:
        q = q.filter(extract("month", Transaction.transaction_date) == month)
    val = q.scalar() or Decimal("0.00")
    return Decimal(str(val)).quantize(Decimal("0.01"))


def get_summary_metrics(
    db: Session, user_id: uuid.UUID, month: Optional[int] = None, year: Optional[int] = None
) -> SummaryMetrics:
    today = date.today()
    mo = month or today.month
    yr = year or today.year

    total_income = _sum_transactions(db, user_id, "income")
    total_expenses = _sum_transactions(db, user_id, "expense")
    total_balance = (total_income - total_expenses).quantize(Decimal("0.01"))

    monthly_income = _sum_transactions(db, user_id, "income", yr, mo)
    monthly_expenses = _sum_transactions(db, user_id, "expense", yr, mo)
    monthly_savings = (monthly_income - monthly_expenses).quantize(Decimal("0.01"))
    savings_pct = (
        round(float(monthly_savings / monthly_income) * 100.0, 2)
        if monthly_income > 0
        else 0.0
    )

    prev_yr, prev_mo = _shift_month(yr, mo, 1)
    prev_income = _sum_transactions(db, user_id, "income", prev_yr, prev_mo)
    prev_expenses = _sum_transactions(db, user_id, "expense", prev_yr, prev_mo)

    income_change = (
        round(float((monthly_income - prev_income) / prev_income) * 100.0, 2)
        if prev_income > 0
        else None
    )
    expense_change = (
        round(float((monthly_expenses - prev_expenses) / prev_expenses) * 100.0, 2)
        if prev_expenses > 0
        else None
    )

    budget_summary = get_budget_summary(db, user_id, mo, yr)

    return SummaryMetrics(
        total_balance=total_balance,
        total_income=total_income,
        total_expenses=total_expenses,
        monthly_income=monthly_income,
        monthly_expenses=monthly_expenses,
        monthly_savings=monthly_savings,
        savings_percentage=savings_pct,
        monthly_budget_limit=budget_summary.total_budgeted,
        monthly_budget_utilization_pct=budget_summary.overall_utilization_pct,
        income_change_pct=income_change,
        expense_change_pct=expense_change,
    )


def get_monthly_trends(
    db: Session, user_id: uuid.UUID, months: int = 12
) -> List[MonthlyTrendPoint]:
    today = date.today()
    txs = (
        db.query(Transaction)
        .filter(Transaction.user_id == user_id)
        .order_by(Transaction.transaction_date.asc())
        .all()
    )

    grouped: Dict[Tuple[int, int], Dict[str, Decimal]] = defaultdict(
        lambda: {"income": Decimal("0.00"), "expense": Decimal("0.00")}
    )
    for tx in txs:
        key = (tx.transaction_date.year, tx.transaction_date.month)
        grouped[key][tx.type] += Decimal(str(tx.amount))

    points: List[MonthlyTrendPoint] = []
    cumulative = Decimal("0.00")
    for back in range(months - 1, -1, -1):
        yr, mo = _shift_month(today.year, today.month, back)
        inc = grouped[(yr, mo)]["income"].quantize(Decimal("0.01"))
        exp = grouped[(yr, mo)]["expense"].quantize(Decimal("0.01"))
        sav = (inc - exp).quantize(Decimal("0.01"))
        cumulative = (cumulative + sav).quantize(Decimal("0.01"))
        points.append(
            MonthlyTrendPoint(
                year=yr,
                month=mo,
                label=f"{yr}-{mo:02d}",
                income=inc,
                expenses=exp,
                savings=sav,
                cumulative_savings=cumulative,
            )
        )
    return points


def get_category_breakdown(
    db: Session,
    user_id: uuid.UUID,
    month: Optional[int] = None,
    year: Optional[int] = None,
    tx_type: str = "expense",
) -> List[CategoryBreakdownItem]:
    q = (
        db.query(Transaction)
        .options(joinedload(Transaction.category))
        .filter(Transaction.user_id == user_id, Transaction.type == tx_type)
    )
    if year is not None:
        q = q.filter(extract("year", Transaction.transaction_date) == year)
    if month is not None:
        q = q.filter(extract("month", Transaction.transaction_date) == month)

    txs = q.all()
    agg: Dict[Optional[uuid.UUID], dict] = {}
    total = Decimal("0.00")

    for tx in txs:
        amt = Decimal(str(tx.amount))
        total += amt
        cid = tx.category_id
        if cid not in agg:
            agg[cid] = {
                "category_id": cid,
                "category_name": tx.category.name if tx.category else "Other",
                "color": tx.category.color if tx.category else "#64748b",
                "amount": Decimal("0.00"),
                "count": 0,
            }
        agg[cid]["amount"] += amt
        agg[cid]["count"] += 1

    items: List[CategoryBreakdownItem] = []
    for entry in agg.values():
        amt = entry["amount"].quantize(Decimal("0.01"))
        pct = round(float(amt / total) * 100.0, 2) if total > 0 else 0.0
        items.append(
            CategoryBreakdownItem(
                category_id=entry["category_id"],
                category_name=entry["category_name"],
                color=entry["color"],
                amount=amt,
                percentage=pct,
                transaction_count=entry["count"],
            )
        )

    items.sort(key=lambda x: x.amount, reverse=True)
    return items


def detect_recurring_expenses(db: Session, user_id: uuid.UUID) -> List[RecurringExpenseItem]:
    txs = (
        db.query(Transaction)
        .options(joinedload(Transaction.category))
        .filter(Transaction.user_id == user_id, Transaction.type == "expense")
        .order_by(Transaction.transaction_date.desc())
        .all()
    )

    results: List[RecurringExpenseItem] = []
    seen_keys = set()

    # 1. Explicitly flagged recurring transactions
    for tx in txs:
        if tx.is_recurring:
            key = (tx.description.lower().strip(), tx.category_id)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            interval = tx.recurring_interval or "monthly"
            results.append(
                RecurringExpenseItem(
                    id=tx.id,
                    description=tx.description,
                    merchant=tx.merchant,
                    category_name=tx.category.name if tx.category else "Other",
                    amount=Decimal(str(tx.amount)).quantize(Decimal("0.01")),
                    interval=interval,
                    last_date=tx.transaction_date,
                    next_expected_date=_next_expected_date(tx.transaction_date, interval),
                    source="marked_recurring",
                )
            )

    # 2. Statistical pattern detection across distinct months
    by_desc: Dict[str, List[Transaction]] = defaultdict(list)
    for tx in txs:
        if not tx.is_recurring:
            label = (tx.merchant or tx.description).lower().strip()
            by_desc[label].append(tx)

    for label, group in by_desc.items():
        distinct_months = {(t.transaction_date.year, t.transaction_date.month) for t in group}
        if len(distinct_months) >= 3:
            amounts = [float(t.amount) for t in group]
            avg_amt = sum(amounts) / len(amounts)
            if avg_amt <= 0:
                continue
            max_dev = max(abs(a - avg_amt) / avg_amt for a in amounts)
            if max_dev <= 0.25:
                latest = group[0]
                key = (latest.description.lower().strip(), latest.category_id)
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                results.append(
                    RecurringExpenseItem(
                        id=latest.id,
                        description=latest.description,
                        merchant=latest.merchant,
                        category_name=latest.category.name if latest.category else "Other",
                        amount=Decimal(str(round(avg_amt, 2))),
                        interval="monthly",
                        last_date=latest.transaction_date,
                        next_expected_date=_next_expected_date(latest.transaction_date, "monthly"),
                        source="pattern_detected",
                    )
                )

    results.sort(key=lambda x: x.next_expected_date)
    return results


def detect_unusual_spending(
    db: Session, user_id: uuid.UUID, month: Optional[int] = None, year: Optional[int] = None
) -> List[UnusualSpendingAlert]:
    today = date.today()
    mo = month or today.month
    yr = year or today.year

    txs = (
        db.query(Transaction)
        .options(joinedload(Transaction.category))
        .filter(Transaction.user_id == user_id, Transaction.type == "expense")
        .all()
    )
    if len(txs) < 5:
        return []

    by_cat: Dict[str, List[Transaction]] = defaultdict(list)
    for tx in txs:
        cat_name = tx.category.name if tx.category else "Other"
        by_cat[cat_name].append(tx)

    alerts: List[UnusualSpendingAlert] = []
    for cat_name, cat_txs in by_cat.items():
        historical = [
            float(t.amount)
            for t in cat_txs
            if not (t.transaction_date.year == yr and t.transaction_date.month == mo)
        ]
        if len(historical) < 2:
            historical = [float(t.amount) for t in cat_txs]
        if len(historical) < 2:
            continue

        mean_val = sum(historical) / len(historical)
        variance = sum((x - mean_val) ** 2 for x in historical) / len(historical)
        std_val = math.sqrt(variance)

        # Evaluate target month transactions
        target_txs = [
            t for t in cat_txs if t.transaction_date.year == yr and t.transaction_date.month == mo
        ]
        for tx in target_txs:
            amt = float(tx.amount)
            z_score = (amt - mean_val) / std_val if std_val > 1.0 else (amt / mean_val - 1.0) * 2.0
            if (z_score >= 1.8 and amt >= mean_val * 1.5) or (mean_val > 0 and amt >= mean_val * 2.5 and amt >= 100):
                ratio = round(amt / mean_val, 1) if mean_val > 0 else 0.0
                alerts.append(
                    UnusualSpendingAlert(
                        transaction_id=tx.id,
                        description=tx.description,
                        merchant=tx.merchant,
                        category_name=cat_name,
                        amount=Decimal(str(tx.amount)).quantize(Decimal("0.01")),
                        category_average=Decimal(str(round(mean_val, 2))),
                        z_score=round(z_score, 2),
                        transaction_date=tx.transaction_date,
                        explanation=(
                            f"${amt:,.2f} spent on '{tx.description}' in {cat_name} is {ratio}x higher "
                            f"than your historical category average of ${mean_val:,.2f} (z-score {z_score:.2f})."
                        ),
                    )
                )

    alerts.sort(key=lambda x: x.z_score, reverse=True)
    return alerts


def generate_financial_insights(
    db: Session, user_id: uuid.UUID, month: Optional[int] = None, year: Optional[int] = None
) -> InsightsDashboardResponse:
    today = date.today()
    mo = month or today.month
    yr = year or today.year
    prev_yr, prev_mo = _shift_month(yr, mo, 1)

    summary = get_summary_metrics(db, user_id, mo, yr)
    curr_cats = get_category_breakdown(db, user_id, mo, yr, "expense")
    prev_cats = get_category_breakdown(db, user_id, prev_mo, prev_yr, "expense")
    prev_map = {c.category_name: c.amount for c in prev_cats}

    unusual = detect_unusual_spending(db, user_id, mo, yr)
    recurring = detect_recurring_expenses(db, user_id)
    budget_summary = get_budget_summary(db, user_id, mo, yr)

    insights: List[FinancialInsightItem] = []

    # 1. Budget overspending / warning insights
    for b in budget_summary.budgets:
        name = b.category.name if b.category else "Overall Monthly"
        if b.status == "exceeded":
            overspent = (b.spent_amount - b.amount_limit).quantize(Decimal("0.01"))
            insights.append(
                FinancialInsightItem(
                    id=f"budget_exceeded_{name.lower()}",
                    type="overspending",
                    severity="critical",
                    title=f"{name} budget exceeded by ${overspent:,.2f}",
                    summary=f"You spent ${b.spent_amount:,.2f} against a ${b.amount_limit:,.2f} limit ({b.utilization_pct:.1f}%).",
                    explanation=(
                        f"Actual {name} expenses in {yr}-{mo:02d} exceeded your planned budget. "
                        f"Pausing discretionary spending in {name} could save ~${overspent:,.2f} next month."
                    ),
                    potential_monthly_savings=overspent,
                    category_name=name if b.category else None,
                )
            )
        elif b.status == "approaching_limit":
            insights.append(
                FinancialInsightItem(
                    id=f"budget_warn_{name.lower()}",
                    type="overspending",
                    severity="warning",
                    title=f"{name} budget at {b.utilization_pct:.1f}%",
                    summary=f"${b.remaining_amount:,.2f} remaining out of ${b.amount_limit:,.2f}.",
                    explanation=(
                        f"You have crossed your {b.alert_threshold_pct}% alert threshold for {name}. "
                        f"Monitoring remaining purchases will keep you within target."
                    ),
                    category_name=name if b.category else None,
                )
            )

    # 2. Category MoM comparisons
    comparisons = []
    all_cat_names = list({c.category_name for c in curr_cats} | set(prev_map.keys()))
    for name in sorted(all_cat_names):
        curr_amt = next((c.amount for c in curr_cats if c.category_name == name), Decimal("0.00"))
        prev_amt = prev_map.get(name, Decimal("0.00"))
        diff = (curr_amt - prev_amt).quantize(Decimal("0.01"))
        pct_change = round(float(diff / prev_amt) * 100.0, 2) if prev_amt > 0 else (100.0 if curr_amt > 0 else 0.0)
        comparisons.append(
            {
                "category_name": name,
                "current_month": float(curr_amt),
                "previous_month": float(prev_amt),
                "difference": float(diff),
                "change_pct": pct_change,
            }
        )
        if prev_amt > 0 and diff > Decimal("50.00") and pct_change >= 25.0:
            insights.append(
                FinancialInsightItem(
                    id=f"mom_spike_{name.lower()}",
                    type="pattern",
                    severity="warning",
                    title=f"{name} spending increased by {pct_change:.1f}% vs last month",
                    summary=f"Rose from ${prev_amt:,.2f} to ${curr_amt:,.2f} (+${diff:,.2f}).",
                    explanation=(
                        f"Comparing {yr}-{mo:02d} against {prev_yr}-{prev_mo:02d}, {name} had the sharpest "
                        f"upward shift. Reviewing individual transactions in {name} can identify one-off vs recurring drivers."
                    ),
                    potential_monthly_savings=(diff * Decimal("0.5")).quantize(Decimal("0.01")),
                    category_name=name,
                )
            )

    # 3. Savings rate analysis
    if summary.monthly_income > 0:
        if summary.savings_percentage >= 20.0:
            insights.append(
                FinancialInsightItem(
                    id="savings_healthy",
                    type="positive_trend",
                    severity="success",
                    title=f"Strong savings rate of {summary.savings_percentage:.1f}%",
                    summary=f"You saved ${summary.monthly_savings:,.2f} on ${summary.monthly_income:,.2f} income this month.",
                    explanation=(
                        "Your savings rate meets or exceeds the common 20% personal finance benchmark, "
                        "leaving healthy room for emergency reserves or long-term investments."
                    ),
                )
            )
        else:
            target_savings = (summary.monthly_income * Decimal("0.20")).quantize(Decimal("0.01"))
            gap = max(Decimal("0.00"), target_savings - summary.monthly_savings)
            insights.append(
                FinancialInsightItem(
                    id="savings_opportunity",
                    type="savings_opportunity",
                    severity="info",
                    title=f"Savings rate is {summary.savings_percentage:.1f}% (below 20% benchmark)",
                    summary=f"Reducing monthly expenses by ${gap:,.2f} would bring you to a 20% savings rate (${target_savings:,.2f}/mo).",
                    explanation=(
                        f"Based on your ${summary.monthly_income:,.2f} monthly income and ${summary.monthly_expenses:,.2f} "
                        f"expenses, trimming top discretionary categories is the fastest path to boosting savings."
                    ),
                    potential_monthly_savings=gap,
                )
            )

    # 4. Recurring expense commitment insight
    if recurring:
        monthly_rec_total = sum(
            (
                r.amount
                if r.interval == "monthly"
                else (r.amount * 4 if r.interval == "weekly" else r.amount / 12)
                for r in recurring
            ),
            Decimal("0.00"),
        ).quantize(Decimal("0.01"))
        insights.append(
            FinancialInsightItem(
                id="recurring_commitments",
                type="pattern",
                severity="info",
                title=f"{len(recurring)} recurring expenses (~${monthly_rec_total:,.2f}/mo)",
                summary=f"Fixed & recurring charges account for roughly ${monthly_rec_total:,.2f} per month.",
                explanation=(
                    "Identified from explicit recurring tags and multi-month merchant patterns. "
                    "Auditing subscriptions you rarely use is a reliable way to lock in recurring savings."
                ),
            )
        )

    # 5. Unusual spending summary insight
    for alert in unusual[:3]:
        insights.append(
            FinancialInsightItem(
                id=f"anomaly_{alert.transaction_id}",
                type="anomaly",
                severity="warning",
                title=f"Unusual {alert.category_name} charge: ${alert.amount:,.2f}",
                summary=alert.description,
                explanation=alert.explanation,
                category_name=alert.category_name,
            )
        )

    if summary.monthly_income == 0 and summary.monthly_expenses == 0:
        monthly_summary_text = (
            f"No transactions recorded for {yr}-{mo:02d} yet. Add income or expenses, or import a CSV file to unlock personalized insights."
        )
    else:
        top_cat = curr_cats[0].category_name if curr_cats else "N/A"
        top_amt = curr_cats[0].amount if curr_cats else Decimal("0.00")
        monthly_summary_text = (
            f"For {yr}-{mo:02d}, total income was ${summary.monthly_income:,.2f} and expenses were "
            f"${summary.monthly_expenses:,.2f}, resulting in net savings of ${summary.monthly_savings:,.2f} "
            f"({summary.savings_percentage:.1f}% savings rate). Top spending category: {top_cat} (${top_amt:,.2f})."
        )

    return InsightsDashboardResponse(
        unusual_spending=unusual,
        recurring_expenses=recurring,
        insights=insights,
        category_comparisons=comparisons,
        monthly_summary_text=monthly_summary_text,
    )


def list_notifications(db: Session, user_id: uuid.UUID, unread_only: bool = False) -> List[Notification]:
    q = db.query(Notification).filter(Notification.user_id == user_id)
    if unread_only:
        q = q.filter(Notification.is_read.is_(False))
    return q.order_by(Notification.created_at.desc()).limit(50).all()


def mark_notification_read(db: Session, user_id: uuid.UUID, notification_id: Optional[uuid.UUID] = None) -> int:
    q = db.query(Notification).filter(Notification.user_id == user_id, Notification.is_read.is_(False))
    if notification_id is not None:
        q = q.filter(Notification.id == notification_id)
    updated = q.update({"is_read": True})
    db.commit()
    return updated
