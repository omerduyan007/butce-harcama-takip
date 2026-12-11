"""Gelir/Gider işlemi iş mantığı servisi (FR-02, FR-03, NFR-01)."""

from datetime import date
from typing import Any

from app.models.transaction_model import Transaction
from app.models.user_model import User
from app.observers.event_bus import DomainEventBus, TransactionCreatedEvent
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_repository import TransactionRepository
from app.schemas.transaction_schema import (
    TransactionCreateRequest,
    TransactionUpdateRequest,
)
from app.services.category_service import CategoryNotFoundError
from app.services.transaction_factory import (
    TransactionFactory,
    TransactionValidationError,
)


class TransactionNotFoundError(Exception):
    """İşlem bulunamadığında veya başka kullanıcıya ait olduğunda fırlatılır."""


class CategoryTypeMismatchError(Exception):
    """İşlem türü (INCOME/EXPENSE) ile kategori türü uyuşmadığında fırlatılır."""


class TransactionService:
    """İşlem CRUD iş kurallarını yürüten servis. Soyut repository arayüzlerine bağlıdır."""

    def __init__(
        self,
        tx_repo: TransactionRepository,
        category_repo: CategoryRepository,
        event_bus: DomainEventBus | None = None,
    ) -> None:
        self._tx_repo = tx_repo
        self._category_repo = category_repo
        self._event_bus = event_bus

    def _publish_transaction_event(
        self, transaction: Transaction
    ) -> list[dict[str, Any]]:
        """İşlem sonrası olay veri yolunu tetikler ve gözlemci uyarılarını toplar."""
        event = TransactionCreatedEvent(transaction=transaction)
        if self._event_bus is not None:
            self._event_bus.publish(event)
        return event.alerts

    def _validate_category_for_user(
        self, user_id: int, category_id: int | None, tx_type: str
    ) -> None:
        """Kategorinin kullanıcıya erişilebilir olduğunu ve işlem türüyle uyuştuğunu doğrular."""
        if category_id is None:
            return

        category = self._category_repo.get_by_id(user_id=user_id, category_id=category_id)
        if category is None:
            raise CategoryNotFoundError("Belirtilen kategori bulunamadı.")

        if category.type != tx_type:
            raise CategoryTypeMismatchError(
                "İşlem türü ile kategori türü uyuşmuyor."
            )

    def create_transaction(
        self, user: User, dto: TransactionCreateRequest
    ) -> tuple[Transaction, list[dict[str, Any]]]:
        """Yeni gelir/gider işlemi oluşturur, kaydeder ve olay veri yoluna yayınlar."""
        self._validate_category_for_user(
            user_id=user.id, category_id=dto.category_id, tx_type=dto.type
        )

        transaction = TransactionFactory.create(
            user=user,
            amount_kurus=None,
            type=dto.type,
            date=dto.transaction_date,
            description=dto.description,
            category_id=dto.category_id,
            source=dto.source,
            amount_tl=dto.amount,
        )
        saved = self._tx_repo.add(transaction)
        alerts = self._publish_transaction_event(saved)
        return saved, alerts

    def list_transactions(
        self,
        user_id: int,
        start_date: date | None = None,
        end_date: date | None = None,
        category_id: int | None = None,
        tx_type: str | None = None,
    ) -> list[Transaction]:
        """Kullanıcının işlemlerini isteğe bağlı filtrelerle listeler."""
        return self._tx_repo.list_for_user(
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
            category_id=category_id,
            tx_type=tx_type,
        )

    def get_transaction(self, user_id: int, transaction_id: int) -> Transaction:
        """Kullanıcıya ait tek bir işlemi getirir; bulunamazsa 404 hatası fırlatır."""
        transaction = self._tx_repo.get_by_id(
            user_id=user_id, transaction_id=transaction_id
        )
        if transaction is None:
            raise TransactionNotFoundError("İşlem bulunamadı.")
        return transaction

    def update_transaction(
        self, user: User, transaction_id: int, dto: TransactionUpdateRequest
    ) -> tuple[Transaction, list[dict[str, Any]]]:
        """Kullanıcıya ait işlemi günceller ve olay veri yoluna yayınlar."""
        transaction = self.get_transaction(
            user_id=user.id, transaction_id=transaction_id
        )

        new_type = dto.type if dto.type is not None else transaction.type
        if "category_id" in dto.model_fields_set:
            new_category_id = dto.category_id
        else:
            new_category_id = transaction.category_id

        self._validate_category_for_user(
            user_id=user.id, category_id=new_category_id, tx_type=new_type
        )

        if dto.amount is not None:
            transaction.amount_kurus = TransactionFactory.tl_to_kurus(dto.amount)

        if dto.transaction_date is not None:
            transaction.transaction_date = dto.transaction_date

        if dto.description is not None:
            transaction.description = dto.description.strip()

        transaction.type = new_type
        transaction.category_id = new_category_id

        updated = self._tx_repo.update(transaction)
        alerts = self._publish_transaction_event(updated)
        return updated, alerts

    def delete_transaction(self, user_id: int, transaction_id: int) -> None:
        """Kullanıcıya ait işlemi siler; bulunamazsa 404 hatası fırlatır."""
        deleted = self._tx_repo.delete(user_id=user_id, transaction_id=transaction_id)
        if not deleted:
            raise TransactionNotFoundError("İşlem bulunamadı.")
