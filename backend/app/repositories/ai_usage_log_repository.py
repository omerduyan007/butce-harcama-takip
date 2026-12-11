"""Yapay Zeka Kullanım Kaydı (AI_USAGE_LOG) repository arayüzü ve SQLAlchemy gerçeklemesi."""

from abc import ABC, abstractmethod

from sqlalchemy.orm import Session

from app.models.ai_usage_log_model import AIUsageLog


class AIUsageLogRepository(ABC):
    """AI kullanım ve hata logları veri erişim soyutlaması (03-class.md, NFR-09)."""

    @abstractmethod
    def save(self, log: AIUsageLog) -> AIUsageLog:
        """Yeni bir AI kullanım kaydını veritabanına yazar."""

    @abstractmethod
    def list_for_user(self, user_id: int) -> list[AIUsageLog]:
        """Belirtilen kullanıcıya ait AI kullanım kayıtlarını kronolojik olarak listeler."""


class SqlAlchemyAIUsageLogRepository(AIUsageLogRepository):
    """AIUsageLogRepository arayüzünün SQLAlchemy ORM gerçeklemesi."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, log: AIUsageLog) -> AIUsageLog:
        self._session.add(log)
        self._session.commit()
        self._session.refresh(log)
        return log

    def list_for_user(self, user_id: int) -> list[AIUsageLog]:
        return (
            self._session.query(AIUsageLog)
            .filter(AIUsageLog.user_id == user_id)
            .order_by(AIUsageLog.id.asc())
            .all()
        )
