"""Kimlik doğrulama uç noktaları (FR-01, NFR-01)."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_auth_service, get_current_user
from app.models.user_model import User
from app.schemas.auth_schema import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserPreferencesUpdateRequest,
    UserResponse,
)
from app.services.auth_service import (
    AuthService,
    EmailAlreadyExistsError,
    InvalidCredentialsError,
)

router = APIRouter(prefix="/api/auth", tags=["Kimlik Doğrulama"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Yeni kullanıcı kaydı",
)
def register(
    payload: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    """Yeni kullanıcı kaydı oluşturur; aynı e-posta varsa 409 döner."""
    try:
        user = auth_service.register(payload)
    except EmailAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Kullanıcı girişi",
)
def login(
    payload: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    """E-posta ve parola doğrular; hatalıysa Türkçe mesajla 401 döner."""
    try:
        token = auth_service.login(payload)
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc
    return TokenResponse(access_token=token)


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Aktif kullanıcı bilgisi",
)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    """Geçerli Bearer token ile oturum açmış kullanıcının profilini döner."""
    return UserResponse.model_validate(current_user)


@router.patch(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Aktif kullanıcı tercihlerini güncelle",
)
def update_me(
    payload: UserPreferencesUpdateRequest,
    current_user: User = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    """Oturum açmış kullanıcının ai_enabled ve saat dilimi tercihlerini günceller."""
    updated = auth_service.update_preferences(user=current_user, dto=payload)
    return UserResponse.model_validate(updated)
