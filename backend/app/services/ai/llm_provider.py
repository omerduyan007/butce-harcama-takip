"""AI sağlayıcı soyut arayüzü ve veri modelleri (Strategy Deseni - ADR-03, 03-class.md)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date


class AIProviderError(Exception):
    """Harici veya yerel AI sağlayıcı hatasında fırlatılır."""

    def __init__(self, message: str, error_code: str = "PROVIDER_ERROR") -> None:
        super().__init__(message)
        self.error_code = error_code


class AIProviderTimeoutError(AIProviderError):
    """AI sağlayıcı belirlenen zaman aşımı süresini aştığında fırlatılır (NFR-05)."""

    def __init__(self, message: str = "Yapay zeka sağlayıcısı zaman aşımına uğradı.") -> None:
        super().__init__(message, error_code="TIMEOUT")


@dataclass(frozen=True)
class ParsedExpense:
    """Doğal dil metninden ayrıştırılan harcama önizleme modeli."""

    amount_kurus: int | None
    category_name: str | None
    date: date
    description: str
    confidence: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    model_name: str | None = None


class LLMProvider(ABC):
    """Harici LLM ve kural tabanlı yedek sağlayıcılar için ortak arayüz (FR-05, FR-06)."""

    provider_name: str = "unknown"

    @abstractmethod
    def parse_expense(
        self,
        text: str,
        categories: list[str],
        today: date,
        timezone: str,
    ) -> ParsedExpense:
        """Serbest Türkçe harcama metnini yapılandırılmış alanlara ayrıştırır."""

    @abstractmethod
    def suggest_category(
        self,
        description: str,
        categories: list[str],
    ) -> str | None:
        """Harcama açıklamasına göre mevcut kategorilerden en uygununu önerir."""
