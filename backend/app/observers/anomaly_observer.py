"""Anormal harcama tespit gözlemcisi (AnomalyObserver - FR-08, ADR-04, 03-class.md)."""

from app.observers.event_bus import TransactionCreatedEvent, TransactionObserver
from app.repositories.transaction_repository import TransactionRepository
from app.services.analytics.anomaly_strategy import AnomalyStrategy
from app.services.transaction_factory import TransactionFactory


class AnomalyObserver(TransactionObserver):
    """Gider işleminde aynı kategorideki geçmiş harcamalarla Z-skoru kontrolü yapan gözlemci."""

    def __init__(
        self,
        anomaly_strategy: AnomalyStrategy,
        tx_repo: TransactionRepository,
    ) -> None:
        self._anomaly_strategy = anomaly_strategy
        self._tx_repo = tx_repo

    def handle(self, event: TransactionCreatedEvent) -> None:
        """Yalnızca EXPENSE işlemlerinde anomali kontrolü yapar; anomaliyse işaretler ve uyarır."""
        tx = event.transaction
        if tx.type != "EXPENSE":
            return

        history = self._tx_repo.list_category_expense_history(
            user_id=tx.user_id,
            category_id=tx.category_id,
            exclude_transaction_id=tx.id,
        )
        if not self._anomaly_strategy.is_anomaly(tx.amount_kurus, history):
            return

        reason = "Kategori ortalamasının belirgin şekilde üzerinde harcama (Z-skoru > 2)."
        if hasattr(tx, "is_anomaly"):
            tx.is_anomaly = True
            if hasattr(tx, "anomaly_reason"):
                tx.anomaly_reason = reason
            self._tx_repo.update(tx)

        amount_tl = TransactionFactory.kurus_to_tl(tx.amount_kurus)
        event.add_alert(
            {
                "type": "ANOMALY",
                "level": "ANOMALY",
                "transaction_id": tx.id,
                "amount_tl": str(amount_tl),
                "message": f"Olağan dışı yüksek harcama tespit edildi ({amount_tl} TL).",
            }
        )
