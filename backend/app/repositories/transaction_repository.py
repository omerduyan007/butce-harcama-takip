"""İşlem (Transaction) repository soyut arayüz iskeleti (03-class.md)."""

from abc import ABC, abstractmethod
from typing import Any

from app.models.transaction_model import Transaction


class TransactionRepository(ABC):
    """Gelir/gider işlemleri için veri erişim soyutlaması."""

    @abstractmethod
    def save(self, tx: Transaction) -> Transaction:
        """İşlemi veritabanına kaydeder."""

    @abstractmethod
    def find_by_user(self, user_id: int, filters: dict[str, Any] | None = None) -> list[Transaction]:
        """Kullanıcıya ait işlemleri filtrelere göre listeler."""

    @abstractmethod
    def sum_monthly_expense(
        self, user_id: int, year_month: str, category_id: int | None = None
    ) -> int:
        """Belirli ay ve isteğe bağlı kategori için toplam gideri kuruş cinsinden döner."""
