"""Kimlik doğrulama iş mantığı servisi (FR-01, NFR-01)."""

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user_model import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth_schema import (
    LoginRequest,
    RegisterRequest,
    UserPreferencesUpdateRequest,
)


class EmailAlreadyExistsError(Exception):
    """Aynı e-posta adresiyle mükerrer kayıt denendiğinde fırlatılır."""


class InvalidCredentialsError(Exception):
    """E-posta, parola veya oturum belirteci geçersiz olduğunda fırlatılır."""


class AuthService:
    """Kullanıcı kayıt, giriş ve kimlik doğrulama servisi. Soyut UserRepository'ye bağlıdır."""

    def __init__(self, user_repo: UserRepository) -> None:
        self._user_repo = user_repo

    def register(self, dto: RegisterRequest) -> User:
        """Yeni kullanıcı oluşturur; e-posta zaten kayıtlıysa hata fırlatır."""
        normalized_email = dto.email.strip().lower()
        existing = self._user_repo.get_by_email(normalized_email)
        if existing is not None:
            raise EmailAlreadyExistsError("Bu e-posta adresi ile zaten bir hesap mevcut.")

        user = User(
            email=normalized_email,
            password_hash=hash_password(dto.password),
            full_name=dto.full_name.strip(),
        )
        return self._user_repo.save(user)

    def login(self, dto: LoginRequest) -> str:
        """Kullanıcı bilgilerini doğrular ve 60 dk geçerli JWT erişim belirteci döner."""
        normalized_email = dto.email.strip().lower()
        user = self._user_repo.get_by_email(normalized_email)
        if user is None or not verify_password(dto.password, user.password_hash):
            raise InvalidCredentialsError("E-posta veya parola hatalı.")

        return create_access_token(user_id=user.id)

    def get_user_by_id(self, user_id: int) -> User:
        """Kimliğe göre kullanıcıyı getirir; bulunamazsa yetkisiz hatası fırlatır."""
        user = self._user_repo.get_by_id(user_id)
        if user is None:
            raise InvalidCredentialsError("Geçersiz veya bulunamayan kullanıcı oturumu.")
        return user

    def update_preferences(
        self, user: User, dto: UserPreferencesUpdateRequest
    ) -> User:
        """Kullanıcının ai_enabled (NFR-08) ve saat dilimi tercihlerini günceller."""
        if dto.ai_enabled is not None:
            user.ai_enabled = dto.ai_enabled
        if dto.timezone is not None:
            user.timezone = dto.timezone.strip()
        return self._user_repo.save(user)
