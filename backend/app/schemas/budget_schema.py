"""Aylık bütçe istek ve yanıt Pydantic şemaları (FR-04)."""

from datetime import datetime
from decimal import Decimal
import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

_MONTH_PATTERN = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def _validate_month(value: str) -> str:
    """Ay bilgisinin YYYY-MM formatında olduğunu doğrular."""
    if not _MONTH_PATTERN.match(value):
        raise ValueError("Ay bilgisi YYYY-MM formatında olmalıdır (ör. 2026-12).")
    return value


def _validate_tl_limit(value: Decimal) -> Decimal:
    """TL bütçe limitinin pozitif ve en fazla 2 ondalık basamaklı olduğunu doğrular."""
    if not value.is_finite():
        raise ValueError("Bütçe limiti geçerli ve sonlu bir sayı olmalıdır.")
    if value <= Decimal("0"):
        raise ValueError("Bütçe limiti sıfırdan büyük olmalıdır.")
    exponent = value.as_tuple().exponent
    if isinstance(exponent, int) and exponent < -2:
        raise ValueError("Bütçe limiti en fazla 2 ondalık basamak içerebilir.")
    return value


class BudgetCreateRequest(BaseModel):
    """Aylık bütçe oluşturma veya güncelleme (upsert) isteği şeması."""

    category_id: int | None = None
    month: str
    limit: Decimal
    warn_threshold_pct: int = Field(default=80, ge=1, le=99)

    @field_validator("month")
    @classmethod
    def _check_month(cls, value: str) -> str:
        return _validate_month(value)

    @field_validator("limit")
    @classmethod
    def _check_limit(cls, value: Decimal) -> Decimal:
        return _validate_tl_limit(value)


class BudgetUpdateRequest(BaseModel):
    """Mevcut bütçe kaydını güncelleme isteği şeması."""

    limit: Decimal | None = None
    warn_threshold_pct: int | None = Field(default=None, ge=1, le=99)

    @field_validator("limit")
    @classmethod
    def _check_limit(cls, value: Decimal | None) -> Decimal | None:
        if value is None:
            return None
        return _validate_tl_limit(value)


class BudgetResponse(BaseModel):
    """Bütçe yanıt şeması (limit TL cinsinden Decimal olarak döner)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    category_id: int | None
    month: str
    limit: Decimal
    warn_threshold_pct: int
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="before")
    @classmethod
    def _from_orm_budget(cls, data: Any) -> Any:
        if hasattr(data, "limit_kurus"):
            return {
                "id": data.id,
                "user_id": data.user_id,
                "category_id": data.category_id,
                "month": data.year_month,
                "limit": (Decimal(data.limit_kurus) / Decimal("100")).quantize(
                    Decimal("0.01")
                ),
                "warn_threshold_pct": data.warn_threshold_pct,
                "created_at": data.created_at,
                "updated_at": data.updated_at,
            }
        return data


class BudgetStatusItemResponse(BaseModel):
    """Aylık bütçe gerçekleşme durumu yanıt şeması."""

    budget_id: int
    category_id: int | None
    category_name: str
    month: str
    limit: Decimal
    spent: Decimal
    percentage: Decimal
    status: Literal["OK", "WARNING", "EXCEEDED"]
