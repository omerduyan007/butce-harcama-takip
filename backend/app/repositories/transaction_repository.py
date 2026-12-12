"""Gelir/Gider işlemi (Transaction) repository arayüzü ve SQLAlchemy gerçeklemesi."""

from abc import ABC, abstractmethod
import calendar
from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.transaction_model import Transaction


class TransactionRepository(ABC):
    """İşlem veri erişim soyutlaması (03-class.md). Tüm sorgular user_id ile filtrelenir."""

    @abstractmethod
    def add(self, transaction: Transaction) -> Transaction:
        """Yeni bir gelir/gider işlemini veritabanına ekler."""

    @abstractmethod
    def get_by_id(self, user_id: int, transaction_id: int) -> Transaction | None:
        """Yalnızca ilgili kullanıcıya ait işlemi kimliğiyle getirir; aksi halde None döner."""

    @abstractmethod
    def list_for_user(
        self,
        user_id: int,
        start_date: date | None = None,
        end_date: date | None = None,
        category_id: int | None = None,
        tx_type: str | None = None,
    ) -> list[Transaction]:
        """Kullanıcıya ait işlemleri isteğe bağlı tarih, kategori ve tür filtreleriyle listeler."""

    @abstractmethod
    def update(self, transaction: Transaction) -> Transaction:
        """Mevcut işlemi günceller."""

    @abstractmethod
    def delete(self, user_id: int, transaction_id: int) -> bool:
        """Yalnızca kullanıcıya ait işlemi siler; bulunamazsa False döner."""

    @abstractmethod
    def sum_monthly_expense(
        self,
        user_id: int,
        year: int,
        month: int,
        category_id: int | None = None,
    ) -> int:
        """Belirtilen yıl ve aydaki toplam gideri kuruş cinsinden döner (yalnızca EXPENSE)."""

    @abstractmethod
    def sum_by_category_for_month(
        self,
        user_id: int,
        year: int,
        month: int,
    ) -> list[tuple[int | None, int]]:
        """Belirtilen aydaki giderleri SQL tarafında kategoriye göre toplar."""

    @abstractmethod
    def sum_monthly_totals(
        self,
        user_id: int,
        year: int,
        month: int,
    ) -> dict[str, int]:
        """Belirtilen aydaki INCOME ve EXPENSE toplamlarını kuruş cinsinden döner."""

    @abstractmethod
    def list_recent_monthly_expense_totals(
        self,
        user_id: int,
        months: int = 3,
    ) -> list[int]:
        """Kullanıcının gider kaydı bulunan son N ayının aylık toplamlarını kronolojik döner."""

    @abstractmethod
    def list_category_expense_history(
        self,
        user_id: int,
        category_id: int | None,
        exclude_transaction_id: int | None = None,
    ) -> list[int]:
        """Aynı kategorideki geçmiş gider tutarlarını (kuruş) döner."""

    @abstractmethod
    def list_anomalies_for_month(
        self,
        user_id: int,
        year: int,
        month: int,
    ) -> list[Transaction]:
        """Belirtilen aydaki anormal gider işlemlerini listeler."""


class SqlAlchemyTransactionRepository(TransactionRepository):
    """TransactionRepository arayüzünün SQLAlchemy ORM gerçeklemesi."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, transaction: Transaction) -> Transaction:
        self._session.add(transaction)
        self._session.commit()
        self._session.refresh(transaction)
        return transaction

    def get_by_id(self, user_id: int, transaction_id: int) -> Transaction | None:
        return (
            self._session.query(Transaction)
            .filter(
                Transaction.id == transaction_id,
                Transaction.user_id == user_id,
            )
            .first()
        )

    def list_for_user(
        self,
        user_id: int,
        start_date: date | None = None,
        end_date: date | None = None,
        category_id: int | None = None,
        tx_type: str | None = None,
    ) -> list[Transaction]:
        query = self._session.query(Transaction).filter(Transaction.user_id == user_id)

        if start_date is not None:
            query = query.filter(Transaction.transaction_date >= start_date)
        if end_date is not None:
            query = query.filter(Transaction.transaction_date <= end_date)
        if category_id is not None:
            query = query.filter(Transaction.category_id == category_id)
        if tx_type is not None:
            query = query.filter(Transaction.type == tx_type)

        return query.order_by(
            Transaction.transaction_date.desc(), Transaction.id.desc()
        ).all()

    def update(self, transaction: Transaction) -> Transaction:
        self._session.add(transaction)
        self._session.commit()
        self._session.refresh(transaction)
        return transaction

    def delete(self, user_id: int, transaction_id: int) -> bool:
        transaction = self.get_by_id(user_id=user_id, transaction_id=transaction_id)
        if transaction is None:
            return False
        self._session.delete(transaction)
        self._session.commit()
        return True

    def sum_monthly_expense(
        self,
        user_id: int,
        year: int,
        month: int,
        category_id: int | None = None,
    ) -> int:
        start_date = date(year, month, 1)
        last_day = calendar.monthrange(year, month)[1]
        end_date = date(year, month, last_day)

        query = self._session.query(
            func.coalesce(func.sum(Transaction.amount_kurus), 0)
        ).filter(
            Transaction.user_id == user_id,
            Transaction.type == "EXPENSE",
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date,
        )
        if category_id is not None:
            query = query.filter(Transaction.category_id == category_id)

        return int(query.scalar() or 0)

    def sum_by_category_for_month(
        self,
        user_id: int,
        year: int,
        month: int,
    ) -> list[tuple[int | None, int]]:
        start_date = date(year, month, 1)
        last_day = calendar.monthrange(year, month)[1]
        end_date = date(year, month, last_day)

        total_expr = func.coalesce(func.sum(Transaction.amount_kurus), 0)
        rows = (
            self._session.query(Transaction.category_id, total_expr)
            .filter(
                Transaction.user_id == user_id,
                Transaction.type == "EXPENSE",
                Transaction.transaction_date >= start_date,
                Transaction.transaction_date <= end_date,
            )
            .group_by(Transaction.category_id)
            .all()
        )
        return [(cat_id, int(total)) for cat_id, total in rows]

    def sum_monthly_totals(
        self,
        user_id: int,
        year: int,
        month: int,
    ) -> dict[str, int]:
        start_date = date(year, month, 1)
        last_day = calendar.monthrange(year, month)[1]
        end_date = date(year, month, last_day)

        total_expr = func.coalesce(func.sum(Transaction.amount_kurus), 0)
        rows = (
            self._session.query(Transaction.type, total_expr)
            .filter(
                Transaction.user_id == user_id,
                Transaction.transaction_date >= start_date,
                Transaction.transaction_date <= end_date,
            )
            .group_by(Transaction.type)
            .all()
        )
        totals = {"INCOME": 0, "EXPENSE": 0}
        for tx_type, total in rows:
            if tx_type in totals:
                totals[tx_type] = int(total)
        return totals

    def list_recent_monthly_expense_totals(
        self,
        user_id: int,
        months: int = 3,
    ) -> list[int]:
        month_col = func.strftime("%Y-%m", Transaction.transaction_date)
        total_expr = func.coalesce(func.sum(Transaction.amount_kurus), 0)
        rows = (
            self._session.query(month_col, total_expr)
            .filter(
                Transaction.user_id == user_id,
                Transaction.type == "EXPENSE",
            )
            .group_by(month_col)
            .order_by(month_col.desc())
            .limit(months)
            .all()
        )
        return [int(total) for _, total in reversed(rows)]

    def list_category_expense_history(
        self,
        user_id: int,
        category_id: int | None,
        exclude_transaction_id: int | None = None,
    ) -> list[int]:
        query = self._session.query(Transaction.amount_kurus).filter(
            Transaction.user_id == user_id,
            Transaction.type == "EXPENSE",
        )
        if category_id is None:
            query = query.filter(Transaction.category_id.is_(None))
        else:
            query = query.filter(Transaction.category_id == category_id)

        if exclude_transaction_id is not None:
            query = query.filter(Transaction.id != exclude_transaction_id)

        return [int(amount) for (amount,) in query.all()]

    def list_anomalies_for_month(
        self,
        user_id: int,
        year: int,
        month: int,
    ) -> list[Transaction]:
        start_date = date(year, month, 1)
        last_day = calendar.monthrange(year, month)[1]
        end_date = date(year, month, last_day)

        return (
            self._session.query(Transaction)
            .filter(
                Transaction.user_id == user_id,
                Transaction.type == "EXPENSE",
                Transaction.is_anomaly.is_(True),
                Transaction.transaction_date >= start_date,
                Transaction.transaction_date <= end_date,
            )
            .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
            .all()
        )
