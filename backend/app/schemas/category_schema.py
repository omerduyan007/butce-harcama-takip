"""Kategori istek ve yanıt Pydantic şemaları (FR-03)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

CategoryType = Literal["INCOME", "EXPENSE"]


class CategoryCreateRequest(BaseModel):
    """Yeni özel kategori oluşturma isteği şeması."""

    name: str = Field(min_length=1, max_length=100)
    type: CategoryType

    @field_validator("name")
    @classmethod
    def _validate_name_not_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Kategori adı boş bırakılamaz.")
        return stripped


class CategoryUpdateRequest(BaseModel):
    """Özel kategori güncelleme isteği şeması."""

    name: str | None = Field(default=None, min_length=1, max_length=100)
    type: CategoryType | None = None

    @field_validator("name")
    @classmethod
    def _validate_name_not_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("Kategori adı boş bırakılamaz.")
        return stripped


class CategoryResponse(BaseModel):
    """Kategori yanıt şeması."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    name: str
    type: str
    is_system: bool
    created_at: datetime
