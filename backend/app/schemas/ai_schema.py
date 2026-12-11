"""Doğal dil ayrıştırma (AI) istek ve yanıt Pydantic şemaları (FR-05)."""

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ParseTransactionRequest(BaseModel):
    """Doğal dille harcama ayrıştırma isteği şeması."""

    text: str = Field(min_length=1, max_length=500)

    @field_validator("text")
    @classmethod
    def _validate_text_not_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Harcama metni boş bırakılamaz.")
        return stripped


class ParseTransactionPreviewResponse(BaseModel):
    """Kullanıcı onayına sunulan harcama önizleme yanıtı (veritabanına yazılmaz)."""

    amount_tl: Decimal
    type: Literal["INCOME", "EXPENSE"] = "EXPENSE"
    category_id: int | None
    date: date
    description: str
    parsed_by: Literal["gemini", "rule_based"]
    warnings: list[str] = Field(default_factory=list)
