"""RuleBasedProvider, PII maskeleme ve AIProviderFactory birim testleri (gerçek ağ çağrısı yok)."""

from datetime import date

from app.services.ai.ai_provider_factory import AIProviderFactory
from app.services.ai.ai_service import mask_pii
from app.services.ai.rule_based_provider import RuleBasedProvider

_DEFAULT_CATS = ["Market", "Fatura", "Ulaşım", "Eğlence", "Sağlık", "Diğer"]


def test_rule_based_parses_turkish_expense_with_relative_date() -> None:
    """'dün markette 250 TL harcadım' ifadesi doğru kuruş, tarih ve kategoriyle ayrıştırılır."""
    provider = RuleBasedProvider()
    today = date(2026, 12, 11)

    parsed = provider.parse_expense(
        text="dün markette 250 TL harcadım",
        categories=_DEFAULT_CATS,
        today=today,
        timezone="Europe/Istanbul",
    )

    assert parsed.amount_kurus == 25000
    assert parsed.date == date(2026, 12, 10)
    assert parsed.category_name == "Market"


def test_rule_based_parses_currency_formats_and_keywords() -> None:
    """TL sembolü, binlik/ondalık ayracı, evvelsi gün ve kategori anahtar kelimeleri çalışır."""
    provider = RuleBasedProvider()
    today = date(2026, 12, 11)

    p1 = provider.parse_expense(
        text="evvelsi gün migros 1.250,50 TL",
        categories=_DEFAULT_CATS,
        today=today,
        timezone="Europe/Istanbul",
    )
    assert p1.amount_kurus == 125050
    assert p1.date == date(2026, 12, 9)
    assert p1.category_name == "Market"

    p2 = provider.parse_expense(
        text="bugün taksi 180₺",
        categories=_DEFAULT_CATS,
        today=today,
        timezone="Europe/Istanbul",
    )
    assert p2.amount_kurus == 18000
    assert p2.date == today
    assert p2.category_name == "Ulaşım"

    assert provider.suggest_category("elektrik faturası", _DEFAULT_CATS) == "Fatura"
    assert provider.suggest_category("netflix aboneliği", _DEFAULT_CATS) == "Eğlence"
    assert provider.suggest_category("eczane ilaç", _DEFAULT_CATS) == "Sağlık"


def test_rule_based_returns_none_amount_when_missing() -> None:
    """Tutar içermeyen metinde amount_kurus None döner."""
    provider = RuleBasedProvider()
    parsed = provider.parse_expense(
        text="dün markette alışveriş yaptım",
        categories=_DEFAULT_CATS,
        today=date(2026, 12, 11),
        timezone="Europe/Istanbul",
    )
    assert parsed.amount_kurus is None


def test_pii_masking_hides_email_and_phone_but_keeps_amount() -> None:
    """E-posta ve telefon numaraları maskelenir; tutar ve tarih korunur (NFR-08)."""
    raw = "ali.veli@example.com 0555 123 45 67 numaralı fatura için 1.250,50 TL ödedim 2026-12-11"
    masked = mask_pii(raw)

    assert "ali.veli@example.com" not in masked
    assert "0555 123 45 67" not in masked
    assert "[EPOSTA]" in masked
    assert "[TELEFON]" in masked
    assert "1.250,50 TL" in masked
    assert "2026-12-11" in masked


def test_ai_provider_factory_returns_rule_based_when_api_key_missing() -> None:
    """API anahtarı boşsa AIProviderFactory doğrudan RuleBasedProvider üretir."""
    provider = AIProviderFactory.create_primary(api_key="")
    assert isinstance(provider, RuleBasedProvider)
    assert provider.provider_name == "rule_based"


def test_rule_based_maps_extended_market_keywords() -> None:
    """manav, bakkal, kasap, fırın ve pazar anahtar kelimeleri Market kategorisine eşlenir."""
    provider = RuleBasedProvider()
    for word in ("manav", "bakkal", "kasap", "fırın", "pazar"):
        assert (
            provider.suggest_category(f"bugün {word} alışverişi", _DEFAULT_CATS)
            == "Market"
        )
