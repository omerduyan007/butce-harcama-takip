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
