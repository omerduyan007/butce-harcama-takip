"""TransactionFactory birim testleri."""

from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from app.models.user_model import User
from app.services.transaction_factory import (
    TransactionFactory,
    TransactionValidationError,
)


def _make_user(user_id: int = 1, timezone: str = "Europe/Istanbul") -> User:
    return User(
        id=user_id,
        email="test@example.com",
        password_hash="hashed",
        full_name="Test Kullanıcı",
        timezone=timezone,
    )


def test_tl_to_kurus_exact_decimal_conversion() -> None:
    """TL tutarı float kullanılmadan kesin biçimde kuruşa çevrilir."""
    assert TransactionFactory.tl_to_kurus(Decimal("250.50")) == 25050
    assert TransactionFactory.tl_to_kurus(Decimal("19.99")) == 1999
    assert TransactionFactory.tl_to_kurus(Decimal("100")) == 10000


def test_tl_to_kurus_rejects_non_positive_and_three_decimals() -> None:
    """Sıfır/negatif tutar ve 3 ondalık basamaklı tutar reddedilir."""
    with pytest.raises(TransactionValidationError):
        TransactionFactory.tl_to_kurus(Decimal("0"))

    with pytest.raises(TransactionValidationError):
        TransactionFactory.tl_to_kurus(Decimal("-15.00"))

    with pytest.raises(TransactionValidationError):
        TransactionFactory.tl_to_kurus(Decimal("12.345"))


def test_create_uses_user_timezone_today_when_date_is_none() -> None:
    """Tarih verilmezse kullanıcının saat dilimindeki bugünün tarihi atanır."""
    user = _make_user(timezone="Europe/Istanbul")
    expected_today = datetime.now(ZoneInfo("Europe/Istanbul")).date()

    tx = TransactionFactory.create(
        user=user,
        amount_kurus=12500,
        type="EXPENSE",
        date=None,
        description="  Market alışverişi  ",
        category_id=1,
        source="MANUAL",
    )

    assert tx.user_id == 1
    assert tx.amount_kurus == 12500
    assert tx.transaction_date == expected_today
    assert tx.description == "Market alışverişi"
    assert tx.type == "EXPENSE"


def test_create_rejects_invalid_type_and_non_positive_kurus() -> None:
    """Geçersiz işlem türü veya sıfır/negatif kuruş tutarı reddedilir."""
    user = _make_user()

    with pytest.raises(TransactionValidationError):
        TransactionFactory.create(
            user=user,
            amount_kurus=0,
            type="EXPENSE",
            date=date(2026, 12, 11),
        )

    with pytest.raises(TransactionValidationError):
        TransactionFactory.create(
            user=user,
            amount_kurus=1000,
            type="TRANSFER",
            date=date(2026, 12, 11),
        )
