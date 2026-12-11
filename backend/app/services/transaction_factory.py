"""Gelir/Gider işlemi üretim fabrikası (Factory Deseni - ADR-05, 03-class.md)."""

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.models.transaction_model import Transaction
from app.models.user_model import User

VALID_TRANSACTION_TYPES = frozenset({"INCOME", "EXPENSE"})
VALID_TRANSACTION_SOURCES = frozenset({"MANUAL", "NLP"})
_DEFAULT_TIMEZONE = "Europe/Istanbul"


class TransactionValidationError(ValueError):
    """İşlem üretim kuralları ihlal edildiğinde fırlatılan alan hatası."""


class TransactionFactory:
    """İşlem nesnelerini tek noktada doğrulayıp üreten fabrika sınıfı."""

    @staticmethod
    def tl_to_kurus(amount_tl: Decimal) -> int:
        """TL cinsinden Decimal tutarı kesin aritmetikle kuruşa (int) çevirir."""
        if not isinstance(amount_tl, Decimal):
            raise TransactionValidationError("Tutar geçerli bir ondalık sayı olmalıdır.")

        if not amount_tl.is_finite():
            raise TransactionValidationError("Tutar sonlu bir sayı olmalıdır.")

        if amount_tl <= Decimal("0"):
            raise TransactionValidationError("Tutar sıfırdan büyük olmalıdır.")

        exponent = amount_tl.as_tuple().exponent
        if isinstance(exponent, int) and exponent < -2:
            raise TransactionValidationError("Tutar en fazla 2 ondalık basamak içerebilir.")

        try:
            scaled = (amount_tl * Decimal("100")).to_integral_exact()
        except (InvalidOperation, ValueError) as exc:
            raise TransactionValidationError("Tutar kuruşa çevrilemedi.") from exc

        amount_kurus = int(scaled)
        if amount_kurus <= 0:
            raise TransactionValidationError("Tutar sıfırdan büyük olmalıdır.")

        return amount_kurus

    @staticmethod
    def kurus_to_tl(amount_kurus: int) -> Decimal:
        """Kuruş cinsinden tam sayıyı 2 basamaklı TL Decimal değerine çevirir."""
        return (Decimal(amount_kurus) / Decimal("100")).quantize(Decimal("0.01"))

    @staticmethod
    def resolve_transaction_date(user: User, tx_date: date | None) -> date:
        """Tarih verilmemişse kullanıcının saat dilimindeki bugünün tarihini döner."""
        if tx_date is not None:
            return tx_date

        tz_name = getattr(user, "timezone", None) or _DEFAULT_TIMEZONE
        try:
            tz = ZoneInfo(tz_name)
        except ZoneInfoNotFoundError:
            tz = ZoneInfo(_DEFAULT_TIMEZONE)

        return datetime.now(tz).date()

    @classmethod
    def create(
        cls,
        user: User,
        amount_kurus: int | None,
        type: str,
        date: date | None = None,
        description: str = "",
        category_id: int | None = None,
        source: str = "MANUAL",
        *,
        amount_tl: Decimal | None = None,
    ) -> Transaction:
        """Ortak doğrulama kurallarını uygulayarak Transaction nesnesi üretir."""
        if type not in VALID_TRANSACTION_TYPES:
            raise TransactionValidationError(
                "İşlem türü yalnızca INCOME veya EXPENSE olabilir."
            )

        if source not in VALID_TRANSACTION_SOURCES:
            raise TransactionValidationError(
                "İşlem kaynağı yalnızca MANUAL veya NLP olabilir."
            )

        if amount_tl is not None:
            resolved_kurus = cls.tl_to_kurus(amount_tl)
        elif amount_kurus is not None:
            if not isinstance(amount_kurus, int) or isinstance(amount_kurus, bool):
                raise TransactionValidationError("Kuruş tutarı tam sayı olmalıdır.")
            if amount_kurus <= 0:
                raise TransactionValidationError("Tutar sıfırdan büyük olmalıdır.")
            resolved_kurus = amount_kurus
        else:
            raise TransactionValidationError("İşlem tutarı belirtilmelidir.")

        resolved_date = cls.resolve_transaction_date(user=user, tx_date=date)
        clean_description = (description or "").strip()

        return Transaction(
            user_id=user.id,
            category_id=category_id,
            type=type,
            amount_kurus=resolved_kurus,
            currency="TRY",
            transaction_date=resolved_date,
            description=clean_description,
            source=source,
        )
