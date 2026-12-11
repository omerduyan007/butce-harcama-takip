"""Aylık Bütçe Limiti (BUDGET) ORM modeli."""

from datetime import UTC, datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _utcnow() -> datetime:
    """UTC zaman damgası üretir."""
    return datetime.now(UTC)


class Budget(Base):
    """Genel veya kategori bazlı aylık bütçe limitleri tablosu (02-er.md BUDGET)."""

    __tablename__ = "budgets"
    __table_args__ = (
        CheckConstraint("limit_kurus > 0", name="ck_budget_limit_kurus_positive"),
        UniqueConstraint(
            "user_id", "category_id", "year_month", name="uq_budget_user_cat_month"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("categories.id", ondelete="CASCADE"), nullable=True, index=True
    )
    year_month: Mapped[str] = mapped_column(String(7), nullable=False)
    limit_kurus: Mapped[int] = mapped_column(Integer, nullable=False)
    warn_threshold_pct: Mapped[int] = mapped_column(Integer, default=80, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )
