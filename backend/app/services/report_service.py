from collections import defaultdict
import csv
from datetime import date
from decimal import Decimal
import io
from typing import Dict, List, Optional, Tuple
import uuid

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session, joinedload

from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.analytics import CategoryBreakdownItem, MonthlyTrendPoint
from app.schemas.report import FinancialReportResponse


def resolve_report_period(
    report_type: str,
    month: Optional[int] = None,
    year: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> Tuple[date, date, str]:
    today = date.today()
    yr = year or today.year
    mo = month or today.month

    if report_type == "annual":
        s = date(yr, 1, 1)
        e = date(yr, 12, 31)
        return s, e, f"Annual Report {yr}"

    if report_type == "custom" and start_date and end_date:
        return start_date, end_date, f"{start_date.isoformat()} to {end_date.isoformat()}"

    # Monthly
    s = date(yr, mo, 1)
    if mo == 12:
        e = date(yr, 12, 31)
    else:
        from datetime import timedelta
        e = date(yr, mo + 1, 1) - timedelta(days=1)
    return s, e, f"Monthly Report {yr}-{mo:02d}"


def build_financial_report(
    db: Session,
    user: User,
    report_type: str = "monthly",
    month: Optional[int] = None,
    year: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> FinancialReportResponse:
    s_date, e_date, label = resolve_report_period(
        report_type, month, year, start_date, end_date
    )

    txs = (
        db.query(Transaction)
        .options(joinedload(Transaction.category))
        .filter(
            Transaction.user_id == user.id,
            Transaction.transaction_date >= s_date,
            Transaction.transaction_date <= e_date,
        )
        .order_by(Transaction.transaction_date.desc())
        .all()
    )

    total_income = Decimal("0.00")
    total_expenses = Decimal("0.00")
    cat_agg: Dict[Optional[uuid.UUID], dict] = {}
    monthly_agg: Dict[Tuple[int, int], Dict[str, Decimal]] = defaultdict(
        lambda: {"income": Decimal("0.00"), "expense": Decimal("0.00")}
    )

    expense_txs: List[Transaction] = []
    for tx in txs:
        amt = Decimal(str(tx.amount))
        monthly_agg[(tx.transaction_date.year, tx.transaction_date.month)][tx.type] += amt
        if tx.type == "income":
            total_income += amt
        else:
            total_expenses += amt
            expense_txs.append(tx)
            cid = tx.category_id
            if cid not in cat_agg:
                cat_agg[cid] = {
                    "category_id": cid,
                    "category_name": tx.category.name if tx.category else "Other",
                    "color": tx.category.color if tx.category else "#64748b",
                    "amount": Decimal("0.00"),
                    "count": 0,
                }
            cat_agg[cid]["amount"] += amt
            cat_agg[cid]["count"] += 1

    total_income = total_income.quantize(Decimal("0.01"))
    total_expenses = total_expenses.quantize(Decimal("0.01"))
    net_savings = (total_income - total_expenses).quantize(Decimal("0.01"))
    savings_rate = (
        round(float(net_savings / total_income) * 100.0, 2) if total_income > 0 else 0.0
    )

    cat_items: List[CategoryBreakdownItem] = []
    for entry in cat_agg.values():
        amt = entry["amount"].quantize(Decimal("0.01"))
        pct = round(float(amt / total_expenses) * 100.0, 2) if total_expenses > 0 else 0.0
        cat_items.append(
            CategoryBreakdownItem(
                category_id=entry["category_id"],
                category_name=entry["category_name"],
                color=entry["color"],
                amount=amt,
                percentage=pct,
                transaction_count=entry["count"],
            )
        )
    cat_items.sort(key=lambda x: x.amount, reverse=True)

    monthly_points: List[MonthlyTrendPoint] = []
    cum = Decimal("0.00")
    for (yr, mo) in sorted(monthly_agg.keys()):
        inc = monthly_agg[(yr, mo)]["income"].quantize(Decimal("0.01"))
        exp = monthly_agg[(yr, mo)]["expense"].quantize(Decimal("0.01"))
        sav = (inc - exp).quantize(Decimal("0.01"))
        cum = (cum + sav).quantize(Decimal("0.01"))
        monthly_points.append(
            MonthlyTrendPoint(
                year=yr,
                month=mo,
                label=f"{yr}-{mo:02d}",
                income=inc,
                expenses=exp,
                savings=sav,
                cumulative_savings=cum,
            )
        )

    expense_txs.sort(key=lambda t: t.amount, reverse=True)

    return FinancialReportResponse(
        report_type=report_type,
        start_date=s_date,
        end_date=e_date,
        period_label=label,
        currency=user.currency,
        total_income=total_income,
        total_expenses=total_expenses,
        net_savings=net_savings,
        savings_rate_pct=savings_rate,
        transaction_count=len(txs),
        category_breakdown=cat_items,
        monthly_breakdown=monthly_points,
        top_expenses=expense_txs[:10],
    )


def export_report_csv(
    db: Session,
    user: User,
    report_type: str = "monthly",
    month: Optional[int] = None,
    year: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> bytes:
    report = build_financial_report(db, user, report_type, month, year, start_date, end_date)
    txs = (
        db.query(Transaction)
        .options(joinedload(Transaction.category))
        .filter(
            Transaction.user_id == user.id,
            Transaction.transaction_date >= report.start_date,
            Transaction.transaction_date <= report.end_date,
        )
        .order_by(Transaction.transaction_date.desc())
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["FinTrack AI Financial Report", report.period_label])
    writer.writerow(["User", user.full_name, "Currency", user.currency])
    writer.writerow(["Total Income", f"{report.total_income:.2f}", "Total Expenses", f"{report.total_expenses:.2f}"])
    writer.writerow(["Net Savings", f"{report.net_savings:.2f}", "Savings Rate (%)", f"{report.savings_rate_pct:.2f}"])
    writer.writerow([])
    writer.writerow(["Date", "Type", "Category", "Description", "Merchant", "Amount", "Recurring"])
    for tx in txs:
        writer.writerow(
            [
                tx.transaction_date.isoformat(),
                tx.type,
                tx.category.name if tx.category else "Other",
                tx.description,
                tx.merchant or "",
                f"{tx.amount:.2f}",
                "Yes" if tx.is_recurring else "No",
            ]
        )
    return output.getvalue().encode("utf-8")


def export_report_pdf(
    db: Session,
    user: User,
    report_type: str = "monthly",
    month: Optional[int] = None,
    year: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> bytes:
    report = build_financial_report(db, user, report_type, month, year, start_date, end_date)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title=f"FinTrack AI - {report.period_label}")
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph(f"FinTrack AI — {report.period_label}", styles["Title"]))
    elements.append(
        Paragraph(
            f"Prepared for: {user.full_name} ({user.email}) | Period: {report.start_date} to {report.end_date}",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 14))

    summary_data = [
        ["Metric", "Value"],
        ["Total Income", f"{report.currency} {report.total_income:,.2f}"],
        ["Total Expenses", f"{report.currency} {report.total_expenses:,.2f}"],
        ["Net Savings", f"{report.currency} {report.net_savings:,.2f}"],
        ["Savings Rate", f"{report.savings_rate_pct:.1f}%"],
        ["Transactions", str(report.transaction_count)],
    ]
    summary_table = Table(summary_data, colWidths=[220, 220])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elements.append(summary_table)
    elements.append(Spacer(1, 18))

    elements.append(Paragraph("Category-Wise Expense Summary", styles["Heading2"]))
    if report.category_breakdown:
        cat_rows = [["Category", "Transactions", "Amount", "Share"]]
        for c in report.category_breakdown:
            cat_rows.append(
                [
                    c.category_name,
                    str(c.transaction_count),
                    f"{report.currency} {c.amount:,.2f}",
                    f"{c.percentage:.1f}%",
                ]
            )
        cat_table = Table(cat_rows, colWidths=[180, 90, 110, 80])
        cat_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#059669")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(cat_table)
    else:
        elements.append(Paragraph("No expenses recorded in this period.", styles["Normal"]))

    doc.build(elements)
    return buf.getvalue()
