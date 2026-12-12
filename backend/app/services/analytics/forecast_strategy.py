"""Harcama tahmin stratejileri (ForecastStrategy - Strategy Deseni, ADR-03, FR-07)."""

from abc import ABC, abstractmethod


class ForecastStrategy(ABC):
    """Aylık harcama tahmini algoritmaları için soyut strateji arayüzü."""

    @abstractmethod
    def forecast(self, monthly_totals_kurus: list[int]) -> int:
        """Geçmiş aylık toplam giderlerden (kuruş) bir sonraki ayın tahminini döner."""


class MovingAverageForecastStrategy(ForecastStrategy):
    """Son 3 ayın hareketli ortalamasıyla gelecek ay harcamasını tahmin eder (FR-07)."""

    def __init__(self, window_size: int = 3) -> None:
        self._window_size = window_size

    def forecast(self, monthly_totals_kurus: list[int]) -> int:
        """Veri yoksa 0; 1-2 ay varsa mevcutların, 3+ ay varsa son 3 ayın tamsayı ortalamasını döner."""
        if not monthly_totals_kurus:
            return 0
        recent = monthly_totals_kurus[-self._window_size :]
        return sum(recent) // len(recent)
