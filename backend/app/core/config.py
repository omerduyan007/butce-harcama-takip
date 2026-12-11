"""Ortam değişkenlerini (.env) yükleyen ve uygulama ayarlarını yöneten modül."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Proje kök dizinindeki .env dosyasını yükle (varsa)
_PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(dotenv_path=_PROJECT_ROOT / ".env")
load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Uygulama çalışma zamanı ayarları. Gizli değerler asla loglanmaz."""

    gemini_api_key: str
    jwt_secret: str
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_timeout_sec: int = 10
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60


def load_settings() -> Settings:
    """Ortam değişkenlerinden ayarları okur; JWT_SECRET yoksa hata fırlatır."""
    jwt_secret = os.getenv("JWT_SECRET", "").strip()
    if not jwt_secret:
        raise RuntimeError(
            "JWT_SECRET ortam değişkeni tanımlı değil; uygulama güvenlik nedeniyle başlatılamaz."
        )

    gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip()
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
    return Settings(
        gemini_api_key=gemini_api_key,
        jwt_secret=jwt_secret,
        gemini_model=gemini_model,
    )


settings = load_settings()
