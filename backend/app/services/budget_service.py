"""Aylık bütçe iş mantığı servisi (FR-04, NFR-01)."""

from decimal import Decimal
import re
from typing import Any

from app.models.budget_model import Budget
from app.repositories.budget_repository import BudgetRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_repository import TransactionRepository
from app.schemas.budget_schema import BudgetCreateRequest, BudgetUpdateRequest
from app.services.category_service import CategoryNotFoundError
from app.services.transaction_factory import TransactionFactory

_MONTH_PATTERN = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


class BudgetNotFoundError(Exception):
    """Bütçe kaydı bulunamadığında veya başka kullanıcıya ait olduğunda fırlatılır."""


class BudgetValidationError(ValueError):
    """Bütçe iş kuralları ihlal edildiğinde fırlatılır."""


class BudgetService:
    """Aylık bütçe yönetimi ve eşik kontrol servisi. Soyut repository arayüzlerine bağlıdır."""

    def __init__(
        self,
        budget_repo: BudgetRepository,
        tx_repo: TransactionRepository,
        category_repo: CategoryRepository,
    ) -> None:
        self._budget_repo = budget_repo
        self._tx_repo = tx_repo
        self._category_repo = category_repo

    @staticmethod
    def _parse_year_month(month: str) -> tuple[int, int]:
        """YYYY-MM metnini (yıl, ay) ikilisine ayrıştırır."""
        match = _MONTH_PATTERN.match(month)
        if not match:
            raise BudgetValidationError(
                "Ay bilgisi YYYY-MM formatında olmalıdır (ör. 2026-12)."
            )
        return int(match.group(1)), int(match.group(2))

    def _resolve_category_name(
        self, user_id: int, category_id: int | None
    ) -> str:
        """Kategori adını çözer; genel bütçe için 'Genel Bütçe' döner."""
        if category_id is None:
            return "Genel Bütçe"
        category = self._category_repo.get_by_id(
            user_id=user_id, category_id=category_id
        )
        return category.name if category is not None else "Kategori"

    @staticmethod
    def _calculate_percentage(spent_kurus: int, limit_kurus: int) -> Decimal:
        """Harcanan/limit yüzdesini kesin Decimal aritmetiğiyle hesaplar."""
        return (
            Decimal(spent_kurus) * Decimal("100") / Decimal(limit_kurus)
        ).quantize(Decimal("0.01"))

    @staticmethod
    def _determine_level(
        spent_kurus: int, limit_kurus: int, warn_threshold_pct: int
    ) -> str:
        """Harcama oranına göre OK, WARNING (%80) veya EXCEEDED (%100) durumunu döner."""
        if spent_kurus >= limit_kurus:
            return "EXCEEDED"
        if spent_kurus * 100 >= limit_kurus * warn_threshold_pct:
            return "WARNING"
        return "OK"

    def upsert_budget(self, user_id: int, dto: BudgetCreateRequest) -> Budget:
        """Kullanıcı için genel veya kategori bazlı aylık bütçe limitini tanımlar/günceller."""
        if dto.category_id is not None:
            category = self._category_repo.get_by_id(
                user_id=user_id, category_id=dto.category_id
            )
            if category is None:
                raise CategoryNotFoundError("Belirtilen kategori bulunamadı.")
            if category.type != "EXPENSE":
                raise BudgetValidationError(
                    "Bütçe limiti yalnızca gider (EXPENSE) kategorileri için tanımlanabilir."
                )

        limit_kurus = TransactionFactory.tl_to_kurus(dto.limit)
        return self._budget_repo.upsert(
            user_id=user_id,
            category_id=dto.category_id,
            month=dto.month,
            limit_kurus=limit_kurus,
            warn_threshold_pct=dto.warn_threshold_pct,
        )

    def list_budgets(
        self, user_id: int, month: str | None = None
    ) -> list[Budget]:
        """Kullanıcının bütçelerini isteğe bağlı ay filtresiyle listeler."""
        if month is not None:
            self._parse_year_month(month)
        return self._budget_repo.list_for_user(user_id=user_id, month=month)

    def update_budget(
        self, user_id: int, budget_id: int, dto: BudgetUpdateRequest
    ) -> Budget:
        """Kullanıcının mevcut bütçe limitini günceller; başkasının kaydı 404 döner."""
        budget = self._budget_repo.get_by_id(user_id=user_id, budget_id=budget_id)
        if budget is None:
            raise BudgetNotFoundError("Bütçe bulunamadı.")

        if dto.limit is not None:
            budget.limit_kurus = TransactionFactory.tl_to_kurus(dto.limit)
        if dto.warn_threshold_pct is not None:
            budget.warn_threshold_pct = dto.warn_threshold_pct

        return self._budget_repo.update(budget)

    def delete_budget(self, user_id: int, budget_id: int) -> None:
        """Kullanıcıya ait bütçeyi siler; başkasının kaydı 404 döner."""
        deleted = self._budget_repo.delete(user_id=user_id, budget_id=budget_id)
        if not deleted:
            raise BudgetNotFoundError("Bütçe bulunamadı.")

    def get_monthly_status(
        self, user_id: int, month: str
    ) -> list[dict[str, Any]]:
        """Belirtilen ay için kullanıcının tüm bütçelerinin gerçekleşme durumunu hesaplar."""
        year, mon = self._parse_year_month(month)
        budgets = self._budget_repo.list_for_user(user_id=user_id, month=month)

        results: list[dict[str, Any]] = []
        for budget in budgets:
            spent_kurus = self._tx_repo.sum_monthly_expense(
                user_id=user_id,
                year=year,
                month=mon,
                category_id=budget.category_id,
            )
            limit_tl = TransactionFactory.kurus_to_tl(budget.limit_kurus)
            spent_tl = TransactionFactory.kurus_to_tl(spent_kurus)
            percentage = self._calculate_percentage(spent_kurus, budget.limit_kurus)
            status = self._determine_level(
                spent_kurus, budget.limit_kurus, budget.warn_threshold_pct
            )
            results.append(
                {
                    "budget_id": budget.id,
                    "category_id": budget.category_id,
                    "category_name": self._resolve_category_name(
                        user_id=user_id, category_id=budget.category_id
                    ),
                    "month": budget.year_month,
                    "limit": limit_tl,
                    "spent": spent_tl,
                    "percentage": percentage,
                    "status": status,
                }
            )
        return results

    def check_budget_status(
        self,
        user_id: int,
        category_id: int | None,
        year_month: str,
    ) -> dict[str, Any] | None:
        """Gider işlemi sonrası ilgili kategori (yoksa genel) limitini denetler; eşik aşıldıysa uyarı döner."""
        year, mon = self._parse_year_month(year_month)

        budget: Budget | None = None
        if category_id is not None:
            budget = self._budget_repo.get_for_month(
                user_id=user_id, month=year_month, category_id=category_id
            )
        if budget is None:
            budget = self._budget_repo.get_for_month(
                user_id=user_id, month=year_month, category_id=None
            )
        if budget is None:
            return None

        spent_kurus = self._tx_repo.sum_monthly_expense(
            user_id=user_id,
            year=year,
            month=mon,
            category_id=budget.category_id,
        )
        level = self._determine_level(
            spent_kurus, budget.limit_kurus, budget.warn_threshold_pct
        )
        if level == "OK":
            return None

        limit_tl = TransactionFactory.kurus_to_tl(budget.limit_kurus)
        spent_tl = TransactionFactory.kurus_to_tl(spent_kurus)
        percentage = self._calculate_percentage(spent_kurus, budget.limit_kurus)
        category_name = self._resolve_category_name(
            user_id=user_id, category_id=budget.category_id
        )

        if level == "EXCEEDED":
            message = (
                f"{category_name} aylık bütçe limiti aşıldı "
                f"(%{percentage}: {spent_tl} TL / {limit_tl} TL)."
            )
        else:
            message = (
                f"{category_name} aylık bütçe limitinin %{percentage}'ine ulaşıldı "
                f"({spent_tl} TL / {limit_tl} TL)."
            )

        return {
            "level": level,
            "category_id": budget.category_id,
            "category_name": category_name,
            "month": year_month,
            "limit_tl": str(limit_tl),
            "spent_tl": str(spent_tl),
            "percentage": float(percentage),
            "message": message,
        }
