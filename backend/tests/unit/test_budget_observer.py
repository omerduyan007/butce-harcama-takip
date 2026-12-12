"""DomainEventBus ve Observer deseni birim testleri."""

from datetime import date
from decimal import Decimal

from app.models.transaction_model import Transaction
from app.models.user_model import User
from app.observers.event_bus import (
    DomainEventBus,
    TransactionCreatedEvent,
    TransactionObserver,
)
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_repository import TransactionRepository
from app.schemas.transaction_schema import TransactionCreateRequest
from app.services.transaction_service import TransactionService


class _FakeRecordingObserver(TransactionObserver):
    """Testlerde olayların iletildiğini doğrulamak için sahte gözlemci."""

    def __init__(self) -> None:
        self.received_events: list[TransactionCreatedEvent] = []

    def handle(self, event: TransactionCreatedEvent) -> None:
        self.received_events.append(event)
        event.add_alert({"level": "INFO", "message": "Sahte observer çalıştı."})


class _FailingObserver(TransactionObserver):
    """Hata fırlatan gözlemci; kaydı ve diğer gözlemcileri bozmamalıdır."""

    def handle(self, event: TransactionCreatedEvent) -> None:
        raise RuntimeError("Gözlemci içinde beklenmeyen hata")


class _InMemoryTransactionRepo(TransactionRepository):
    """Birim test için bellek içi sahte TransactionRepository."""

    def __init__(self) -> None:
        self.items: list[Transaction] = []

    def add(self, transaction: Transaction) -> Transaction:
        transaction.id = len(self.items) + 1
        self.items.append(transaction)
        return transaction

    def get_by_id(self, user_id: int, transaction_id: int) -> Transaction | None:
        return next(
            (t for t in self.items if t.id == transaction_id and t.user_id == user_id),
            None,
        )

    def list_for_user(
        self,
        user_id: int,
        start_date: date | None = None,
        end_date: date | None = None,
        category_id: int | None = None,
        tx_type: str | None = None,
    ) -> list[Transaction]:
        return [t for t in self.items if t.user_id == user_id]

    def update(self, transaction: Transaction) -> Transaction:
        return transaction

    def delete(self, user_id: int, transaction_id: int) -> bool:
        return False

    def sum_monthly_expense(
        self,
        user_id: int,
        year: int,
        month: int,
        category_id: int | None = None,
    ) -> int:
        return 0

    def sum_by_category_for_month(
        self,
        user_id: int,
        year: int,
        month: int,
    ) -> list[tuple[int | None, int]]:
        return []

    def sum_monthly_totals(
        self,
        user_id: int,
        year: int,
        month: int,
    ) -> dict[str, int]:
        return {"INCOME": 0, "EXPENSE": 0}

    def list_recent_monthly_expense_totals(
        self,
        user_id: int,
        months: int = 3,
    ) -> list[int]:
        return []

    def list_category_expense_history(
        self,
        user_id: int,
        category_id: int | None,
        exclude_transaction_id: int | None = None,
    ) -> list[int]:
        return []

    def list_anomalies_for_month(
        self,
        user_id: int,
        year: int,
        month: int,
    ) -> list[Transaction]:
        return []


class _EmptyCategoryRepo(CategoryRepository):
    """Birim test için sahte CategoryRepository."""

    def get_by_id(self, user_id: int, category_id: int):
        return None

    def list_for_user(self, user_id: int):
        return []

    def get_by_name_and_type(self, user_id: int, name: str, cat_type: str):
        return None

    def create(self, category):
        return category

    def update(self, category):
        return category

    def delete(self, user_id: int, category_id: int) -> bool:
        return False

    def save(self, category):
        return category

    def delete_custom(self, user_id: int, category_id: int) -> bool:
        return False


def test_event_bus_notifies_fake_observer_synchronously() -> None:
    """DomainEventBus'a takılan sahte observer olay aldığında alerts listesini doldurur."""
    fake_observer = _FakeRecordingObserver()
    bus = DomainEventBus()
    bus.subscribe(fake_observer)

    tx_repo = _InMemoryTransactionRepo()
    service = TransactionService(
        tx_repo=tx_repo,
        category_repo=_EmptyCategoryRepo(),
        event_bus=bus,
    )
    user = User(
        id=1,
        email="obs@example.com",
        password_hash="hash",
        full_name="Observer Test",
        timezone="Europe/Istanbul",
    )

    saved_tx, alerts = service.create_transaction(
        user=user,
        dto=TransactionCreateRequest(
            type="EXPENSE",
            amount=Decimal("100.00"),
            transaction_date=date(2026, 12, 11),
            description="Test gideri",
        ),
    )

    assert saved_tx.id == 1
    assert len(fake_observer.received_events) == 1
    assert fake_observer.received_events[0].transaction is saved_tx
    assert len(alerts) == 1
    assert alerts[0]["message"] == "Sahte observer çalıştı."


def test_failing_observer_does_not_break_transaction_or_other_observers() -> None:
    """Bir observer hata fırlatsa bile kayıt korunur ve sonraki observer çalışmaya devam eder."""
    failing_observer = _FailingObserver()
    recording_observer = _FakeRecordingObserver()

    bus = DomainEventBus()
    bus.subscribe(failing_observer)
    bus.subscribe(recording_observer)

    tx_repo = _InMemoryTransactionRepo()
    service = TransactionService(
        tx_repo=tx_repo,
        category_repo=_EmptyCategoryRepo(),
        event_bus=bus,
    )
    user = User(
        id=2,
        email="failobs@example.com",
        password_hash="hash",
        full_name="Hata İzolasyonu",
        timezone="Europe/Istanbul",
    )

    saved_tx, alerts = service.create_transaction(
        user=user,
        dto=TransactionCreateRequest(
            type="EXPENSE",
            amount=Decimal("250.00"),
            transaction_date=date(2026, 12, 11),
            description="İzole kayıt",
        ),
    )

    assert saved_tx.id == 1
    assert len(tx_repo.items) == 1
    assert len(recording_observer.received_events) == 1
    assert len(alerts) == 1
    assert alerts[0]["level"] == "INFO"
