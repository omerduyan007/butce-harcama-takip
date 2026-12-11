"""Bütçe (Budget) repository soyut arayüz iskeleti (03-class.md)."""

from abc import ABC, abstractmethod

from app.models.budget_model import Budget


class BudgetRepository(ABC):
    """Aylık bütçe limitleri için veri erişim soyutlaması."""

    @abstractmethod
    def find_active_limits(
        self, user_id: int, year_month: str, category_id: int | None = None
    ) -> list[Budget]:
        """Kullanıcının ilgili ay için aktif bütçe limitlerini getirir."""

    @abstractmethod
    def save(self, budget: Budget) -> Budget:
        """Bütçe limitini veritabanına kaydeder."""
