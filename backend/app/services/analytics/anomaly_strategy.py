"""Anormal harcama tespit stratejileri (AnomalyStrategy - Strategy Deseni, ADR-03, FR-08)."""

from abc import ABC, abstractmethod
from decimal import Decimal


class AnomalyStrategy(ABC):
    """Olağan dışı harcama tespiti için soyut strateji arayüzü."""

    @abstractmethod
    def is_anomaly(self, amount_kurus: int, history_kurus: list[int]) -> bool:
        """Verilen tutarın geçmiş harcamalara göre anormal olup olmadığını döner."""


class ZScoreAnomalyStrategy(AnomalyStrategy):
    """Z-skoru > 2 kuralıyla aynı kategorideki anormal giderleri tespit eder (FR-08)."""

    def __init__(
        self,
        threshold_sigma: Decimal = Decimal("2"),
        min_history_count: int = 5,
    ) -> None:
        self._threshold_sigma = threshold_sigma
        self._min_history_count = min_history_count

    def is_anomaly(self, amount_kurus: int, history_kurus: list[int]) -> bool:
        """En az 5 geçmiş kayıt yoksa veya standart sapma 0 ise False; z-skoru > 2 ise True döner."""
        if len(history_kurus) < self._min_history_count:
            return False

        n = Decimal(len(history_kurus))
        mean = sum(Decimal(x) for x in history_kurus) / n
        variance = sum((Decimal(x) - mean) ** 2 for x in history_kurus) / n
        if variance <= Decimal("0"):
            return False

        std_dev = variance.sqrt()
        if std_dev <= Decimal("0"):
            return False

        z_score = (Decimal(amount_kurus) - mean) / std_dev
        return z_score > self._threshold_sigma
