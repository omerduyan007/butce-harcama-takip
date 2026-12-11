"""Alan olay veri yolu (DomainEventBus) ve Observer soyutlaması (ADR-04, 03-class.md)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import logging
from typing import Any

from app.models.transaction_model import Transaction

logger = logging.getLogger(__name__)


@dataclass
class TransactionCreatedEvent:
    """İşlem kaydedildiğinde veya güncellendiğinde yayınlanan alan olayı."""

    transaction: Transaction
    alerts: list[dict[str, Any]] = field(default_factory=list)

    def add_alert(self, alert: dict[str, Any]) -> None:
        """Dinleyicinin ürettiği uyarıyı olayın alerts listesine ekler."""
        self.alerts.append(alert)


class TransactionObserver(ABC):
    """İşlem olaylarını dinleyen soyut gözlemci (Observer) arayüzü."""

    @abstractmethod
    def handle(self, event: TransactionCreatedEvent) -> None:
        """Yayınlanan işlem olayını işler."""


class DomainEventBus:
    """Dinleyicileri aynı istek içinde senkron ve hata-izole biçimde tetikleyen olay veri yolu."""

    def __init__(self, observers: list[TransactionObserver] | None = None) -> None:
        self._observers: list[TransactionObserver] = list(observers) if observers else []

    def subscribe(self, observer: TransactionObserver) -> None:
        """Yeni bir gözlemciyi olay veri yoluna kaydeder."""
        self._observers.append(observer)

    def publish(self, event: TransactionCreatedEvent) -> None:
        """Tüm kayıtlı gözlemcileri senkron çalıştırır; hata veren gözlemci diğerlerini durdurmaz."""
        for observer in self._observers:
            try:
                observer.handle(event)
            except Exception:
                logger.exception(
                    "Observer çalışırken hata oluştu (%s); işlem kaydı korunuyor.",
                    type(observer).__name__,
                )
