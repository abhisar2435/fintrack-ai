from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas.report import FinancialReportResponse
from app.services.report_service import (
    build_financial_report,
    export_report_csv,
    export_report_pdf,
)

router = APIRouter(prefix="/reports", tags=["Financial Reports & Exports"])


@router.get("", response_model=FinancialReportResponse)
def get_report(
    report_type: str = Query(default="monthly", pattern="^(monthly|annual|custom)$"),
    month: Optional[int] = Query(default=None, ge=1, le=12),
    year: Optional[int] = Query(default=None, ge=2000, le=2100),
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return build_financial_report(db, current_user, report_type, month, year, start_date, end_date)


@router.get("/export/csv")
def download_csv_report(
    report_type: str = Query(default="monthly", pattern="^(monthly|annual|custom)$"),
    month: Optional[int] = Query(default=None, ge=1, le=12),
    year: Optional[int] = Query(default=None, ge=2000, le=2100),
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = export_report_csv(db, current_user, report_type, month, year, start_date, end_date)
    filename = f"fintrack_{report_type}_report.csv"
    return Response(
        content=data,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/export/pdf")
def download_pdf_report(
    report_type: str = Query(default="monthly", pattern="^(monthly|annual|custom)$"),
    month: Optional[int] = Query(default=None, ge=1, le=12),
    year: Optional[int] = Query(default=None, ge=2000, le=2100),
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = export_report_pdf(db, current_user, report_type, month, year, start_date, end_date)
    filename = f"fintrack_{report_type}_report.pdf"
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
