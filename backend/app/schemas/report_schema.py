"""Raporlama, harcama tahmini ve anomali yanıt Pydantic şemaları (FR-07, FR-08, FR-10)."""

from datetime import date

from pydantic import BaseModel


class CategoryBreakdownItemResponse(BaseModel):
    """Kategori bazlı gider dağılımı kalemi."""

    category_id: int | None
    category_name: str
    total_tl: str
    percentage: float


class CategoryBreakdownResponse(BaseModel):
    """Aylık kategori dağılımı raporu yanıt şeması."""

    month: str
    total_expense_tl: str
    items: list[CategoryBreakdownItemResponse]


class MonthlySummaryResponse(BaseModel):
    """Aylık gelir, gider ve net bakiye özeti yanıt şeması."""

    month: str
    total_income_tl: str
    total_expense_tl: str
    net_tl: str


class ForecastResponse(BaseModel):
    """Gelecek ay harcama tahmini yanıt şeması."""

    predicted_amount_tl: str
    months_used: int
    strategy: str


class AnomalyItemResponse(BaseModel):
    """Anormal harcama kaydı yanıt şeması."""

    transaction_id: int
    category_id: int | None
    category_name: str
    amount_tl: str
    transaction_date: date
    description: str
    reason: str
