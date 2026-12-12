"""Raporlama, harcama tahmini ve anomali uç noktaları (FR-07, FR-08, FR-10, NFR-01)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_current_user, get_report_service
from app.models.user_model import User
from app.schemas.report_schema import (
    AnomalyItemResponse,
    CategoryBreakdownResponse,
    ForecastResponse,
    MonthlySummaryResponse,
)
from app.services.report_service import ReportService, ReportValidationError

router = APIRouter(prefix="/api/reports", tags=["Raporlar"])


@router.get(
    "/category-breakdown",
    response_model=CategoryBreakdownResponse,
    status_code=status.HTTP_200_OK,
    summary="Aylık kategori bazlı gider dağılımı",
)
def get_category_breakdown(
    month: str = Query(..., description="YYYY-MM formatında ay bilgisi"),
    current_user: User = Depends(get_current_user),
    report_service: ReportService = Depends(get_report_service),
) -> CategoryBreakdownResponse:
    """Belirtilen aydaki giderlerin kategorilere göre tutar ve yüzde dağılımını döner."""
    try:
        year, mon = report_service.parse_month(month)
    except ReportValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    data = report_service.category_breakdown(
        user_id=current_user.id, year=year, month=mon
    )
    return CategoryBreakdownResponse(**data)


@router.get(
    "/summary",
    response_model=MonthlySummaryResponse,
    status_code=status.HTTP_200_OK,
    summary="Aylık gelir, gider ve net bakiye özeti",
)
def get_monthly_summary(
    month: str = Query(..., description="YYYY-MM formatında ay bilgisi"),
    current_user: User = Depends(get_current_user),
    report_service: ReportService = Depends(get_report_service),
) -> MonthlySummaryResponse:
    """Belirtilen aydaki toplam gelir, toplam gider ve net tutarı döner."""
    try:
        year, mon = report_service.parse_month(month)
    except ReportValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    data = report_service.monthly_summary(
        user_id=current_user.id, year=year, month=mon
    )
    return MonthlySummaryResponse(**data)


@router.get(
    "/forecast",
    response_model=ForecastResponse,
    status_code=status.HTTP_200_OK,
    summary="Gelecek ay harcama tahmini",
)
def get_forecast(
    current_user: User = Depends(get_current_user),
    report_service: ReportService = Depends(get_report_service),
) -> ForecastResponse:
    """Son 3 ayın gider toplamlarından bir sonraki ayın harcama tahminini döner."""
    data = report_service.forecast_next_month(user_id=current_user.id)
    return ForecastResponse(**data)


@router.get(
    "/anomalies",
    response_model=list[AnomalyItemResponse],
    status_code=status.HTTP_200_OK,
    summary="Aylık anormal giderler listesi",
)
def get_anomalies(
    month: str = Query(..., description="YYYY-MM formatında ay bilgisi"),
    current_user: User = Depends(get_current_user),
    report_service: ReportService = Depends(get_report_service),
) -> list[AnomalyItemResponse]:
    """Belirtilen aydaki anormal olarak işaretlenen giderleri döner."""
    try:
        year, mon = report_service.parse_month(month)
    except ReportValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    items = report_service.anomalies(
        user_id=current_user.id, year=year, month=mon
    )
    return [AnomalyItemResponse(**item) for item in items]
