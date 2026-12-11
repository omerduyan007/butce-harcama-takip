"""AI Kullanım Kaydı (AIUsageLog) repository soyut arayüz iskeleti (03-class.md)."""

from abc import ABC, abstractmethod

from app.models.ai_usage_log_model import AIUsageLog


class AIUsageLogRepository(ABC):
    """Yapay zeka çağrı kayıtları için veri erişim soyutlaması."""

    @abstractmethod
    def save(self, log: AIUsageLog) -> AIUsageLog:
        """AI kullanım/hata kaydını veritabanına yazar."""
