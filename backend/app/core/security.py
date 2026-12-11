"""Parola hash'leme (bcrypt) ve JWT belirteci (PyJWT) yardımcıları."""

from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.core.config import settings


def hash_password(plain_password: str) -> str:
    """Düz metin parolayı bcrypt ile tek yönlü hash'ler."""
    password_bytes = plain_password.encode("utf-8")
    hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Düz metin parolanın saklanan bcrypt hash'iyle eşleşip eşleşmediğini doğrular."""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


def create_access_token(user_id: int, expires_minutes: int | None = None) -> str:
    """Belirtilen kullanıcı kimliği için sınırlı süreli (varsayılan 60 dk) JWT üretir."""
    expire_delta = timedelta(minutes=expires_minutes or settings.jwt_expire_minutes)
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + expire_delta,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """JWT belirtecini doğrular ve çözümleyerek payload sözlüğünü döner."""
    return jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
    )
