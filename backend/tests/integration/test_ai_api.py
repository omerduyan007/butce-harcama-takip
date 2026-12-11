"""AI doğal dil ayrıştırma uç noktası entegrasyon testleri (sahte sağlayıcılarla)."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.dependencies import get_primary_llm_provider
from app.main import app
from app.models.ai_usage_log_model import AIUsageLog
from app.services.ai.llm_provider import (
    AIProviderTimeoutError,
    LLMProvider,
    ParsedExpense,
)


class _FakeGeminiSuccessProvider(LLMProvider):
    """Gerçek ağ çağrısı yapmadan başarılı Gemini yanıtı simüle eden sahte sağlayıcı."""

    provider_name = "gemini"

    def __init__(self) -> None:
        self.received_texts: list[str] = []
        self.call_count = 0

    def parse_expense(
        self,
        text: str,
        categories: list[str],
        today: date,
        timezone: str,
    ) -> ParsedExpense:
        self.call_count += 1
        self.received_texts.append(text)
        return ParsedExpense(
            amount_kurus=25000,
            category_name="Market",
            date=today - timedelta(days=1),
            description=text,
            confidence=0.95,
            prompt_tokens=40,
            completion_tokens=20,
            model_name="gemini-3.5-flash-lite",
        )

    def suggest_category(self, description: str, categories: list[str]) -> str | None:
        return "Market"


class _FakeGeminiTimeoutProvider(LLMProvider):
    """Zaman aşımı fırlatan sahte Gemini sağlayıcısı."""

    provider_name = "gemini"

    def __init__(self) -> None:
        self.call_count = 0

    def parse_expense(
        self,
        text: str,
        categories: list[str],
        today: date,
        timezone: str,
    ) -> ParsedExpense:
        self.call_count += 1
        raise AIProviderTimeoutError("Simüle edilmiş zaman aşımı")

    def suggest_category(self, description: str, categories: list[str]) -> str | None:
        raise AIProviderTimeoutError("Simüle edilmiş zaman aşımı")


def _register_and_login(
    client: TestClient, email: str, full_name: str = "Test Kullanıcı"
) -> str:
    reg_resp = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "GucluParola123!",
            "full_name": full_name,
        },
    )
    assert reg_resp.status_code == 201
    login_resp = client.post(
        "/api/auth/login",
        json={"email": email, "password": "GucluParola123!"},
    )
    assert login_resp.status_code == 200
    return login_resp.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_gemini_timeout_falls_back_to_rule_based_and_logs_both(
    client: TestClient, db_session: Session
) -> None:
    """Gemini timeout verince AIService yedeğe geçer, parsed_by='rule_based' döner ve loglar."""
    timeout_provider = _FakeGeminiTimeoutProvider()
    app.dependency_overrides[get_primary_llm_provider] = lambda: timeout_provider
    try:
        token = _register_and_login(client, "timeout@example.com")
        headers = _headers(token)

        resp = client.post(
            "/api/ai/parse-transaction",
            headers=headers,
            json={"text": "dün markette 250 TL harcadım"},
        )
        assert resp.status_code == 200
        data = resp.json()
        expected_yesterday = (
            datetime.now(ZoneInfo("Europe/Istanbul")).date() - timedelta(days=1)
        ).isoformat()

        assert data["amount_tl"] == "250.00"
        assert data["type"] == "EXPENSE"
        assert data["date"] == expected_yesterday
        assert data["parsed_by"] == "rule_based"
        assert data["category_id"] is not None
        assert len(data["warnings"]) == 1

        # İşlem tablosuna KESİNLİKLE yazılmamıştır
        tx_list = client.get("/api/transactions", headers=headers).json()
        assert tx_list == []

        # AI_USAGE_LOG'a TIMEOUT (gemini) ve FALLBACK (rule_based) kayıtları düşer
        logs = db_session.query(AIUsageLog).order_by(AIUsageLog.id.asc()).all()
        assert len(logs) == 2
        assert logs[0].provider == "gemini"
        assert logs[0].status == "TIMEOUT"
        assert logs[1].provider == "rule_based"
        assert logs[1].status == "FALLBACK"
    finally:
        app.dependency_overrides.pop(get_primary_llm_provider, None)


def test_ai_disabled_returns_403_and_never_calls_gemini(client: TestClient) -> None:
    """ai_enabled=false olduğunda 403 döner ve Gemini sağlayıcısı hiç çağrılmaz (NFR-08)."""
    fake_gemini = _FakeGeminiSuccessProvider()
    app.dependency_overrides[get_primary_llm_provider] = lambda: fake_gemini
    try:
        token = _register_and_login(client, "disabled@example.com")
        headers = _headers(token)

        patch_resp = client.patch(
            "/api/auth/me",
            headers=headers,
            json={"ai_enabled": False},
        )
        assert patch_resp.status_code == 200
        assert patch_resp.json()["ai_enabled"] is False

        resp = client.post(
            "/api/ai/parse-transaction",
            headers=headers,
            json={"text": "dün markette 250 TL harcadım"},
        )
        assert resp.status_code == 403
        assert fake_gemini.call_count == 0
    finally:
        app.dependency_overrides.pop(get_primary_llm_provider, None)


def test_missing_amount_returns_422_with_turkish_message(client: TestClient) -> None:
    """Tutar içermeyen metin 422 ve 'Tutar anlaşılamadı, lütfen düzeltin' döner."""
    timeout_provider = _FakeGeminiTimeoutProvider()
    app.dependency_overrides[get_primary_llm_provider] = lambda: timeout_provider
    try:
        token = _register_and_login(client, "noamount@example.com")
        headers = _headers(token)

        resp = client.post(
            "/api/ai/parse-transaction",
            headers=headers,
            json={"text": "dün markette alışveriş yaptım"},
        )
        assert resp.status_code == 422
        assert resp.json()["detail"] == "Tutar anlaşılamadı, lütfen düzeltin"
    finally:
        app.dependency_overrides.pop(get_primary_llm_provider, None)


def test_pii_is_masked_before_sending_to_gemini(
    client: TestClient, db_session: Session
) -> None:
    """Gemini'ye iletilen metinde e-posta ve telefon numarası maskelenir."""
    fake_gemini = _FakeGeminiSuccessProvider()
    app.dependency_overrides[get_primary_llm_provider] = lambda: fake_gemini
    try:
        token = _register_and_login(client, "pii@example.com")
        headers = _headers(token)

        resp = client.post(
            "/api/ai/parse-transaction",
            headers=headers,
            json={
                "text": "fatih@example.com +90 532 111 22 33 dün markette 250 TL harcadım"
            },
        )
        assert resp.status_code == 200
        assert resp.json()["parsed_by"] == "gemini"
        assert len(fake_gemini.received_texts) == 1
        sent_text = fake_gemini.received_texts[0]
        assert "fatih@example.com" not in sent_text
        assert "532 111 22 33" not in sent_text
        assert "[EPOSTA]" in sent_text
        assert "[TELEFON]" in sent_text

        logs = db_session.query(AIUsageLog).all()
        assert len(logs) == 1
        assert logs[0].status == "SUCCESS"
        assert logs[0].provider == "gemini"
    finally:
        app.dependency_overrides.pop(get_primary_llm_provider, None)


def test_ai_parse_respects_user_category_isolation(client: TestClient) -> None:
    """Kullanıcı A'nın ayrıştırması, kullanıcı B'nin özel kategorisiyle eşleşmez."""
    timeout_provider = _FakeGeminiTimeoutProvider()
    app.dependency_overrides[get_primary_llm_provider] = lambda: timeout_provider
    try:
        token_a = _register_and_login(client, "iso_a@example.com", "Kullanıcı A")
        token_b = _register_and_login(client, "iso_b@example.com", "Kullanıcı B")

        # Kullanıcı B özel kategori oluşturur
        cat_b = client.post(
            "/api/categories",
            headers=_headers(token_b),
            json={"name": "Kedi Maması", "type": "EXPENSE"},
        )
        assert cat_b.status_code == 201

        # Kullanıcı A aynı ismi metinde kullansa bile B'nin kategorisine eşlenmez
        resp_a = client.post(
            "/api/ai/parse-transaction",
            headers=_headers(token_a),
            json={"text": "bugün Kedi Maması için 300 TL ödedim"},
        )
        assert resp_a.status_code == 200
        assert resp_a.json()["category_id"] is None

        # JWT olmadan erişim 401
        unauth = client.post(
            "/api/ai/parse-transaction",
            json={"text": "market 100 TL"},
        )
        assert unauth.status_code == 401
    finally:
        app.dependency_overrides.pop(get_primary_llm_provider, None)
