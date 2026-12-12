"""Kural tabanlı yedek AI sağlayıcısı (RuleBasedProvider - NFR-07, ADR-03)."""

from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.services.ai.llm_provider import LLMProvider, ParsedExpense
from app.services.transaction_factory import (
    TransactionFactory,
    TransactionValidationError,
)

# "250 TL", "250₺", "1.250,50 TL", "250,50₺", "250.50 lira" biçimlerini yakalar
_AMOUNT_PATTERN = re.compile(
    r"(?<!\d)(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d+(?:[.,]\d{1,2})?)\s*(?:₺|(?:tl|türk\s+lirası|lira)\b)",
    re.IGNORECASE,
)

_THOUSANDS_ONLY_PATTERN = re.compile(r"^\d{1,3}(?:\.\d{3})+$")
_ISO_DATE_PATTERN = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_TR_DATE_PATTERN = re.compile(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b")

# Anahtar kelime -> varsayılan kategori adı eşlemesi
_CATEGORY_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "Market",
        (
            "migros",
            "bim",
            "a101",
            "şok",
            "sok",
            "market",
            "süpermarket",
            "bakkal",
            "manav",
            "kasap",
            "fırın",
            "firin",
            "pazar",
        ),
    ),
    (
        "Fatura",
        ("fatura", "elektrik", "doğalgaz", "dogalgaz", "internet", "telefon", "su"),
    ),
    (
        "Ulaşım",
        ("otobüs", "otobus", "taksi", "benzin", "akaryakıt", "metro", "dolmuş", "ulaşım", "ulasim"),
    ),
    (
        "Eğlence",
        ("sinema", "netflix", "spotify", "konser", "tiyatro", "oyun", "eğlence", "eglence"),
    ),
    (
        "Sağlık",
        ("eczane", "doktor", "hastane", "ilaç", "ilac", "muayene", "sağlık", "saglik"),
    ),
)

_EXACT_WORD_KEYWORDS = frozenset({"su", "bim", "sok", "şok"})


def _normalize_tr(value: str) -> str:
    """Türkçe karakterleri tutarlı biçimde küçük harfe çevirir."""
    return value.replace("İ", "i").replace("I", "ı").lower()


def _parse_amount_kurus(text: str) -> int | None:
    """Metindeki TL tutarını regex ve Decimal kullanarak kuruşa çevirir (float kullanmaz)."""
    match = _AMOUNT_PATTERN.search(text)
    if not match:
        return None

    raw_number = match.group(1)
    if "." in raw_number and "," in raw_number:
        normalized = raw_number.replace(".", "").replace(",", ".")
    elif "," in raw_number:
        normalized = raw_number.replace(",", ".")
    elif "." in raw_number and _THOUSANDS_ONLY_PATTERN.match(raw_number):
        normalized = raw_number.replace(".", "")
    else:
        normalized = raw_number

    try:
        amount_tl = Decimal(normalized)
        return TransactionFactory.tl_to_kurus(amount_tl)
    except (InvalidOperation, TransactionValidationError, ValueError):
        return None


def _resolve_relative_date(text: str, today: date, timezone: str) -> date:
    """Türkçe göreli tarih ifadelerini kullanıcının saat dilimine göre tarihe çevirir."""
    base_today = today
    if base_today is None:
        try:
            tz = ZoneInfo(timezone or "Europe/Istanbul")
        except ZoneInfoNotFoundError:
            tz = ZoneInfo("Europe/Istanbul")
        base_today = datetime.now(tz).date()

    lowered = _normalize_tr(text)

    if "evvelsi gün" in lowered or "evvelsi gun" in lowered or "önceki gün" in lowered:
        return base_today - timedelta(days=2)
    if re.search(r"\bdün\b|\bdun\b", lowered):
        return base_today - timedelta(days=1)
    if re.search(r"\bbugün\b|\bbugun\b", lowered):
        return base_today

    iso_match = _ISO_DATE_PATTERN.search(text)
    if iso_match:
        try:
            return date(
                int(iso_match.group(1)),
                int(iso_match.group(2)),
                int(iso_match.group(3)),
            )
        except ValueError:
            pass

    tr_match = _TR_DATE_PATTERN.search(text)
    if tr_match:
        try:
            return date(
                int(tr_match.group(3)),
                int(tr_match.group(2)),
                int(tr_match.group(1)),
            )
        except ValueError:
            pass

    return base_today


class RuleBasedProvider(LLMProvider):
    """Ağ çağrısı yapmadan regex ve anahtar kelime kurallarıyla çalışan yedek sağlayıcı."""

    provider_name: str = "rule_based"

    def suggest_category(
        self,
        description: str,
        categories: list[str],
    ) -> str | None:
        lowered = _normalize_tr(description)
        category_lookup = {_normalize_tr(cat): cat for cat in categories}

        for default_category, keywords in _CATEGORY_KEYWORDS:
            for kw in keywords:
                if kw in _EXACT_WORD_KEYWORDS:
                    matched = re.search(rf"(?<!\w){re.escape(kw)}(?!\w)", lowered) is not None
                else:
                    matched = kw in lowered
                if matched:
                    return category_lookup.get(_normalize_tr(default_category), default_category)

        # Kullanıcının özel kategori adı metinde doğrudan geçiyorsa eşleştir
        for norm_cat, original_cat in category_lookup.items():
            if norm_cat and norm_cat in lowered:
                return original_cat

        return None

    def parse_expense(
        self,
        text: str,
        categories: list[str],
        today: date,
        timezone: str,
    ) -> ParsedExpense:
        amount_kurus = _parse_amount_kurus(text)
        parsed_date = _resolve_relative_date(text=text, today=today, timezone=timezone)
        category_name = self.suggest_category(description=text, categories=categories)

        if amount_kurus is not None and category_name is not None:
            confidence = 0.8
        elif amount_kurus is not None:
            confidence = 0.6
        else:
            confidence = 0.2

        return ParsedExpense(
            amount_kurus=amount_kurus,
            category_name=category_name,
            date=parsed_date,
            description=text.strip(),
            confidence=confidence,
            model_name="rule_based",
        )
