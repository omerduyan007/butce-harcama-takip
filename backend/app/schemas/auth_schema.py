"""Kimlik doğrulama ve kullanıcı şemaları (FR-01, NFR-01)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    """Kullanıcı kayıt isteği şeması."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)


class LoginRequest(BaseModel):
    """Kullanıcı giriş isteği şeması."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    """JWT erişim belirteci yanıt şeması."""

    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    """Kullanıcı profil yanıt şeması (parola özeti hariç tutulur)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    ai_enabled: bool
    timezone: str
    created_at: datetime


class UserPreferencesUpdateRequest(BaseModel):
    """Kullanıcı KVKK AI tercihi ve saat dilimi güncelleme şeması (NFR-08)."""

    ai_enabled: bool | None = None
    timezone: str | None = Field(default=None, min_length=1, max_length=64)
