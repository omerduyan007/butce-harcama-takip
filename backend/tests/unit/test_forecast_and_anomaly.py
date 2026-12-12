"""Tahmin, anomali stratejileri, AnomalyObserver ve ReportService birim testleri."""

from datetime import date
from decimal import Decimal

from app.models.transaction_model import Transaction
from app.observers.anomaly_observer import AnomalyObserver
from app.observers.event_bus import DomainEventBus, TransactionCreatedEvent
from app.repositories.category_repository import CategoryRepository
from app.repositories.transaction_repository import TransactionRepository
from app.services.analytics.anomaly_strategy import (
    AnomalyStrategy,
    ZScoreAnomalyStrategy,
)
from app.services.analytics.forecast_strategy import (
    ForecastStrategy,
    MovingAverageForecastStrategy,
)
from app.services.report_service import ReportService


class _FakeForecastStrategy(ForecastStrategy):
    """Strategy deseninin değiştirilebilirliğini kanıtlayan sahte tahmin stratejisi."""

    def forecast(self, monthly_totals_kurus: list[int]) -> int:
        return 77700


class _FakeAnomalyStrategy(AnomalyStrategy):
    """Strategy deseninin değiştirilebilirliğini kanıtlayan sahte anomali stratejisi."""

    def is_anomaly(self, amount_kurus: int, history_kurus: list[int]) -> bool:
        return True


class _RaisingAnomalyStrategy(AnomalyStrategy):
    """Hata fırlatan sahte strateji; AnomalyObserver hatasının kaydı bozmadığını test eder."""

    def is_anomaly(self, amount_kurus: int, history_kurus: list[int]) -> bool:
        raise RuntimeError("Simüle edilmiş strateji hatası")


class _StubTxRepo(TransactionRepository):
    """Birim testleri için bellek içi sahte TransactionRepository."""

    def __init__(self, history: list[int] | None = None, monthly: list[int] | None = None) -> None:
        self.history = history or []
        self.monthly = monthly or []
        self.updated: list[Transaction] = []

    def add(self, transaction: Transaction) -> Transaction:
        return transaction

    def get_by_id(self, user_id: int, transaction_id: int) -> Transaction | None:
        return None

    def list_for_user(
        self,
        user_id: int,
        start_date: date | None = None,
        end_date: date | None = None,
        category_id: int | None = None,
        tx_type: str | None = None,
    ) -> list[Transaction]:
        return []

    def update(self, transaction: Transaction) -> Transaction:
        self.updated.append(transaction)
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
        return self.monthly

    def list_category_expense_history(
        self,
        user_id: int,
        category_id: int | None,
        exclude_transaction_id: int | None = None,
    ) -> list[int]:
        return self.history

    def list_anomalies_for_month(
        self,
        user_id: int,
        year: int,
        month: int,
    ) -> list[Transaction]:
        return []


class _EmptyCategoryRepo(CategoryRepository):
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


def test_moving_average_forecast_strategy_cases() -> None:
    """MovingAverageForecastStrategy 0, 1, 2 ve 3+ ay verisiyle doğru tamsayı kuruş döner."""
    strategy = MovingAverageForecastStrategy()

    assert strategy.forecast([]) == 0
    assert strategy.forecast([12000]) == 12000
    assert strategy.forecast([10000, 20000]) == 15000
    # 4 ay verildiğinde yalnızca son 3 ay (20000, 30000, 40000) alınır
    assert strategy.forecast([10000, 20000, 30000, 40000]) == 30000


def test_zscore_anomaly_strategy_cases() -> None:
    """ZScoreAnomalyStrategy yetersiz veri, sabit veri ve uç değer durumlarını doğru sınıflar."""
    strategy = ZScoreAnomalyStrategy()

    # En az 5 geçmiş kayıt yoksa False
    assert strategy.is_anomaly(50000, [1000, 1100, 1200, 1300]) is False

    # Standart sapma 0 (sabit veri) ise False
    assert strategy.is_anomaly(50000, [1000, 1000, 1000, 1000, 1000]) is False

    # Normal dağılıma yakın veri -> False, belirgin uç değer -> True
    history = [10000, 11000, 9000, 10500, 9500]
    assert strategy.is_anomaly(11000, history) is False
    assert strategy.is_anomaly(50000, history) is True


def test_report_service_accepts_swappable_fake_strategy() -> None:
    """ReportService soyut ForecastStrategy arayüzüne bağlıdır ve sahte strateji takılabilir."""
    report_service = ReportService(
        tx_repo=_StubTxRepo(monthly=[10000, 20000, 30000]),
        category_repo=_EmptyCategoryRepo(),
        forecast_strategy=_FakeForecastStrategy(),
        anomaly_strategy=_FakeAnomalyStrategy(),
    )

    result = report_service.forecast_next_month(user_id=1)
    assert result["predicted_amount_tl"] == "777.00"
    assert result["strategy"] == "_FakeForecastStrategy"


def test_anomaly_observer_adds_alert_and_marks_transaction() -> None:
    """AnomalyObserver uç değer tespit ettiğinde event.alerts'e ekler ve is_anomaly işaretler."""
    tx_repo = _StubTxRepo(history=[10000, 11000, 9000, 10500, 9500])
    observer = AnomalyObserver(
        anomaly_strategy=ZScoreAnomalyStrategy(),
        tx_repo=tx_repo,
    )
    bus = DomainEventBus([observer])

    tx = Transaction(
        id=42,
        user_id=1,
        category_id=1,
        type="EXPENSE",
        amount_kurus=60000,
        currency="TRY",
        transaction_date=date(2026, 12, 12),
        description="Uç harcama",
        source="MANUAL",
        is_anomaly=False,
    )
    event = TransactionCreatedEvent(transaction=tx)
    bus.publish(event)

    assert tx.is_anomaly is True
    assert len(tx_repo.updated) == 1
    assert len(event.alerts) == 1
    assert event.alerts[0]["type"] == "ANOMALY"


def test_failing_anomaly_observer_does_not_break_bus() -> None:
    """AnomalyObserver içinde hata oluşsa bile DomainEventBus exception sızdırmaz."""
    observer = AnomalyObserver(
        anomaly_strategy=_RaisingAnomalyStrategy(),
        tx_repo=_StubTxRepo(history=[10000, 11000, 9000, 10500, 9500]),
    )
    bus = DomainEventBus([observer])
    tx = Transaction(
        id=43,
        user_id=1,
        category_id=1,
        type="EXPENSE",
        amount_kurus=60000,
        currency="TRY",
        transaction_date=date(2026, 12, 12),
        description="Test",
        source="MANUAL",
        is_anomaly=False,
    )
    event = TransactionCreatedEvent(transaction=tx)
    bus.publish(event)

    assert event.alerts == []
    assert tx.is_anomaly is False
