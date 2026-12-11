"""Gelir/Gider işlemi istek ve yanıt Pydantic şemaları (FR-02)."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

TransactionType = Literal["INCOME", "EXPENSE"]
TransactionSource = Literal["MANUAL", "NLP"]


def _validate_tl_amount(value: Decimal) -> Decimal:
    """TL tutarının pozitif ve en fazla 2 ondalık basamaklı olduğunu doğrular."""
    if not value.is_finite():
        raise ValueError("Tutar geçerli ve sonlu bir sayı olmalıdır.")
    if value <= Decimal("0"):
        raise ValueError("Tutar sıfırdan büyük olmalıdır.")
    exponent = value.as_tuple().exponent
    if isinstance(exponent, int) and exponent < -2:
        raise ValueError("Tutar en fazla 2 ondalık basamak içerebilir.")
    return value


class TransactionCreateRequest(BaseModel):
    """Yeni gelir/gider işlemi oluşturma isteği şeması."""

    category_id: int | None = None
    type: TransactionType
    amount: Decimal
    transaction_date: date | None = None
    description: str = Field(default="", max_length=500)
    source: TransactionSource = "MANUAL"

    @field_validator("amount")
    @classmethod
    def _validate_amount(cls, value: Decimal) -> Decimal:
        return _validate_tl_amount(value)


class TransactionUpdateRequest(BaseModel):
    """Mevcut gelir/gider işlemini güncelleme isteği şeması."""

    category_id: int | None = None
    type: TransactionType | None = None
    amount: Decimal | None = None
    transaction_date: date | None = None
    description: str | None = Field(default=None, max_length=500)

    @field_validator("amount")
    @classmethod
    def _validate_amount(cls, value: Decimal | None) -> Decimal | None:
        if value is None:
            return None
        return _validate_tl_amount(value)


class TransactionResponse(BaseModel):
    """İşlem yanıt şeması (tutar TL cinsinden Decimal olarak döner)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    category_id: int | None
    type: str
    amount: Decimal
    currency: str
    transaction_date: date
    description: str
    source: str
    created_at: datetime
    updated_at: datetime
    alerts: list[dict[str, Any]] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _convert_kurus_to_tl(cls, data: Any) -> Any:
        if hasattr(data, "amount_kurus"):
            return {
                "id": data.id,
                "user_id": data.user_id,
                "category_id": data.category_id,
                "type": data.type,
                "amount": (Decimal(data.amount_kurus) / Decimal("100")).quantize(
                    Decimal("0.01")
                ),
                "currency": data.currency,
                "transaction_date": data.transaction_date,
                "description": data.description,
                "source": data.source,
                "created_at": data.created_at,
                "updated_at": data.updated_at,
                "alerts": [],
            }
        return data
