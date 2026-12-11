"""Aylık Bütçe (Budget) repository arayüzü ve SQLAlchemy gerçeklemesi."""

from abc import ABC, abstractmethod

from sqlalchemy.orm import Session

from app.models.budget_model import Budget


class BudgetRepository(ABC):
    """Bütçe veri erişim soyutlaması (03-class.md). Tüm sorgular user_id ile filtrelenir."""

    @abstractmethod
    def upsert(
        self,
        user_id: int,
        category_id: int | None,
        month: str,
        limit_kurus: int,
        warn_threshold_pct: int = 80,
    ) -> Budget:
        """Aynı kullanıcı, kategori (veya genel) ve ay için bütçe oluşturur ya da günceller."""

    @abstractmethod
    def get_by_id(self, user_id: int, budget_id: int) -> Budget | None:
        """Yalnızca ilgili kullanıcıya ait bütçeyi kimliğiyle getirir; aksi halde None döner."""

    @abstractmethod
    def get_for_month(
        self,
        user_id: int,
        month: str,
        category_id: int | None = None,
    ) -> Budget | None:
        """Belirtilen ay ve kategori (veya genel için None) bütçe kaydını getirir."""

    @abstractmethod
    def list_for_user(
        self, user_id: int, month: str | None = None
    ) -> list[Budget]:
        """Kullanıcının bütçe limitlerini (isteğe bağlı ay filtresiyle) listeler."""

    @abstractmethod
    def update(self, budget: Budget) -> Budget:
        """Mevcut bütçe kaydını günceller."""

    @abstractmethod
    def delete(self, user_id: int, budget_id: int) -> bool:
        """Yalnızca kullanıcıya ait bütçeyi siler; bulunamazsa False döner."""


class SqlAlchemyBudgetRepository(BudgetRepository):
    """BudgetRepository arayüzünün SQLAlchemy ORM gerçeklemesi."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, user_id: int, budget_id: int) -> Budget | None:
        return (
            self._session.query(Budget)
            .filter(Budget.id == budget_id, Budget.user_id == user_id)
            .first()
        )

    def get_for_month(
        self,
        user_id: int,
        month: str,
        category_id: int | None = None,
    ) -> Budget | None:
        query = self._session.query(Budget).filter(
            Budget.user_id == user_id,
            Budget.year_month == month,
        )
        if category_id is None:
            query = query.filter(Budget.category_id.is_(None))
        else:
            query = query.filter(Budget.category_id == category_id)
        return query.first()

    def upsert(
        self,
        user_id: int,
        category_id: int | None,
        month: str,
        limit_kurus: int,
        warn_threshold_pct: int = 80,
    ) -> Budget:
        existing = self.get_for_month(
            user_id=user_id, month=month, category_id=category_id
        )
        if existing is not None:
            existing.limit_kurus = limit_kurus
            existing.warn_threshold_pct = warn_threshold_pct
            self._session.add(existing)
            self._session.commit()
            self._session.refresh(existing)
            return existing

        budget = Budget(
            user_id=user_id,
            category_id=category_id,
            year_month=month,
            limit_kurus=limit_kurus,
            warn_threshold_pct=warn_threshold_pct,
        )
        self._session.add(budget)
        self._session.commit()
        self._session.refresh(budget)
        return budget

    def list_for_user(
        self, user_id: int, month: str | None = None
    ) -> list[Budget]:
        query = self._session.query(Budget).filter(Budget.user_id == user_id)
        if month is not None:
            query = query.filter(Budget.year_month == month)
        return query.order_by(
            Budget.year_month.desc(),
            Budget.category_id.is_(None).desc(),
            Budget.id.asc(),
        ).all()

    def update(self, budget: Budget) -> Budget:
        self._session.add(budget)
        self._session.commit()
        self._session.refresh(budget)
        return budget

    def delete(self, user_id: int, budget_id: int) -> bool:
        budget = self.get_by_id(user_id=user_id, budget_id=budget_id)
        if budget is None:
            return False
        self._session.delete(budget)
        self._session.commit()
        return True
