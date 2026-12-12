"""Raporlama, tahmin ve anomali analitik servisi (ReportService - FR-07, FR-08, FR-10)."""

from decimal import Decimal
import re
from typing import Any

from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_repository import TransactionRepository
from app.services.analytics.anomaly_strategy import AnomalyStrategy
from app.services.analytics.forecast_strategy import ForecastStrategy
from app.services.transaction_factory import TransactionFactory

_MONTH_PATTERN = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


class ReportValidationError(ValueError):
    """Rapor sorgu parametreleri geçersiz olduğunda fırlatılır."""


class ReportService:
    """Kategori dağılımı, aylık özet, harcama tahmini ve anomali raporlarını üretir."""

    def __init__(
        self,
        tx_repo: TransactionRepository,
        category_repo: CategoryRepository,
        forecast_strategy: ForecastStrategy,
        anomaly_strategy: AnomalyStrategy,
    ) -> None:
        self._tx_repo = tx_repo
        self._category_repo = category_repo
        self._forecast_strategy = forecast_strategy
        self._anomaly_strategy = anomaly_strategy

    @staticmethod
    def parse_month(month: str) -> tuple[int, int]:
        """YYYY-MM formatındaki ay parametresini (yıl, ay) ikilisine ayrıştırır."""
        match = _MONTH_PATTERN.match(month.strip())
        if not match:
            raise ReportValidationError(
                "Ay bilgisi YYYY-MM formatında olmalıdır (ör. 2026-12)."
            )
        return int(match.group(1)), int(match.group(2))

    def _category_name_map(self, user_id: int) -> dict[int, str]:
        """Kullanıcının erişebildiği kategorileri id -> ad eşlemesine çevirir."""
        return {
            cat.id: cat.name
            for cat in self._category_repo.list_for_user(user_id=user_id)
        }

    def category_breakdown(
        self, user_id: int, year: int, month: int
    ) -> dict[str, Any]:
        """Belirtilen aydaki giderlerin kategorilere göre tutar (TL) ve yüzde dağılımını döner."""
        grouped = self._tx_repo.sum_by_category_for_month(
            user_id=user_id, year=year, month=month
        )
        cat_names = self._category_name_map(user_id=user_id)

        grand_total_kurus = sum(total for _, total in grouped)
        items: list[dict[str, Any]] = []

        for cat_id, total_kurus in sorted(
            grouped, key=lambda pair: pair[1], reverse=True
        ):
            name = (
                "Diğer / Kategorisiz"
                if cat_id is None
                else cat_names.get(cat_id, "Diğer / Kategorisiz")
            )
            if grand_total_kurus > 0:
                pct = (
                    Decimal(total_kurus) * Decimal("100") / Decimal(grand_total_kurus)
                ).quantize(Decimal("0.01"))
            else:
                pct = Decimal("0.00")

            items.append(
                {
                    "category_id": cat_id,
                    "category_name": name,
                    "total_tl": str(TransactionFactory.kurus_to_tl(total_kurus)),
                    "percentage": float(pct),
                }
            )

        return {
            "month": f"{year:04d}-{month:02d}",
            "total_expense_tl": str(TransactionFactory.kurus_to_tl(grand_total_kurus)),
            "items": items,
        }

    def monthly_summary(
        self, user_id: int, year: int, month: int
    ) -> dict[str, Any]:
        """Belirtilen aydaki toplam gelir, toplam gider ve net bakiyeyi TL string olarak döner."""
        totals = self._tx_repo.sum_monthly_totals(
            user_id=user_id, year=year, month=month
        )
        income_kurus = totals.get("INCOME", 0)
        expense_kurus = totals.get("EXPENSE", 0)
        net_kurus = income_kurus - expense_kurus

        return {
            "month": f"{year:04d}-{month:02d}",
            "total_income_tl": str(TransactionFactory.kurus_to_tl(income_kurus)),
            "total_expense_tl": str(TransactionFactory.kurus_to_tl(expense_kurus)),
            "net_tl": str(TransactionFactory.kurus_to_tl(net_kurus)),
        }

    def forecast_next_month(self, user_id: int) -> dict[str, Any]:
        """Son 3 ayın gider toplamlarından bir sonraki ayın harcama tahminini üretir."""
        monthly_totals = self._tx_repo.list_recent_monthly_expense_totals(
            user_id=user_id, months=3
        )
        predicted_kurus = self._forecast_strategy.forecast(monthly_totals)

        return {
            "predicted_amount_tl": str(TransactionFactory.kurus_to_tl(predicted_kurus)),
            "months_used": len(monthly_totals),
            "strategy": type(self._forecast_strategy).__name__,
        }

    def anomalies(
        self, user_id: int, year: int, month: int
    ) -> list[dict[str, Any]]:
        """Belirtilen aydaki anormal gider işlemlerini döner."""
        cat_names = self._category_name_map(user_id=user_id)
        flagged = self._tx_repo.list_anomalies_for_month(
            user_id=user_id, year=year, month=month
        )
        results: list[dict[str, Any]] = []
        for tx in flagged:
            category_name = (
                "Diğer / Kategorisiz"
                if tx.category_id is None
                else cat_names.get(tx.category_id, "Diğer / Kategorisiz")
            )
            results.append(
                {
                    "transaction_id": tx.id,
                    "category_id": tx.category_id,
                    "category_name": category_name,
                    "amount_tl": str(TransactionFactory.kurus_to_tl(tx.amount_kurus)),
                    "transaction_date": tx.transaction_date,
                    "description": tx.description,
                    "reason": tx.anomaly_reason
                    or "Kategori ortalamasının belirgin şekilde üzerinde harcama.",
                }
            )
        return results
