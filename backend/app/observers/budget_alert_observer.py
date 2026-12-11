"""Bütçe eşik uyarı gözlemcisi (BudgetAlertObserver - FR-04, ADR-04, 03-class.md)."""

from app.observers.event_bus import TransactionCreatedEvent, TransactionObserver
from app.services.budget_service import BudgetService


class BudgetAlertObserver(TransactionObserver):
    """Yeni veya güncellenmiş gider işleminde %80/%100 bütçe eşiğini denetleyen gözlemci."""

    def __init__(self, budget_service: BudgetService) -> None:
        self._budget_service = budget_service

    def handle(self, event: TransactionCreatedEvent) -> None:
        """Yalnızca EXPENSE işlemlerinde ilgili kategori (yoksa genel) bütçe limitini kontrol eder."""
        tx = event.transaction
        if tx.type != "EXPENSE":
            return

        year_month = tx.transaction_date.strftime("%Y-%m")
        alert = self._budget_service.check_budget_status(
            user_id=tx.user_id,
            category_id=tx.category_id,
            year_month=year_month,
        )
        if alert is not None:
            event.add_alert(alert)
