"""Yapay zeka orkestrasyon servisi (AIService - ADR-06, NFR-07, NFR-08, NFR-09)."""

import re
import time
from typing import Any

from app.models.ai_usage_log_model import AIUsageLog
from app.repositories.ai_usage_log_repository import AIUsageLogRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.user_repository import UserRepository
from app.services.ai.llm_provider import (
    AIProviderError,
    AIProviderTimeoutError,
    LLMProvider,
    ParsedExpense,
)
from app.services.ai.rule_based_provider import _normalize_tr
from app.services.transaction_factory import TransactionFactory

_EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
_PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}|0\d{10})(?!\d)"
)


def mask_pii(text: str) -> str:
    """Harici AI servisine giden metindeki e-posta ve telefon numaralarını maskeler (NFR-08)."""
    masked = _EMAIL_PATTERN.sub("[EPOSTA]", text)
    masked = _PHONE_PATTERN.sub("[TELEFON]", masked)
    return masked


class AIDisabledError(Exception):
    """Kullanıcının ai_enabled tercihi kapalıyken AI uç noktası çağrıldığında fırlatılır (403)."""


class AmountNotParsedError(Exception):
    """Doğal dil metninden geçerli bir tutar çıkarılamadığında fırlatılır (422)."""


class AIService:
    """KVKK onayı, PII maskeleme, yedek sağlayıcı geçişi ve kullanım loglamasını yönetir."""

    def __init__(
        self,
        primary_provider: LLMProvider,
        fallback_provider: LLMProvider,
        user_repo: UserRepository,
        category_repo: CategoryRepository,
        log_repo: AIUsageLogRepository,
    ) -> None:
        self._primary_provider = primary_provider
        self._fallback_provider = fallback_provider
        self._user_repo = user_repo
        self._category_repo = category_repo
        self._log_repo = log_repo

    def _record_usage(
        self,
        *,
        user_id: int,
        feature: str,
        provider: str,
        status: str,
        latency_ms: int,
        model_name: str | None = None,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        error_code: str | None = None,
    ) -> None:
        """AI çağrı sonucunu AI_USAGE_LOG tablosuna kaydeder; gizli bilgi içermez."""
        self._log_repo.save(
            AIUsageLog(
                user_id=user_id,
                feature=feature,
                provider=provider,
                model_name=model_name,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                latency_ms=max(0, latency_ms),
                status=status,
                error_code=error_code,
            )
        )

    def _run_fallback(
        self,
        *,
        user_id: int,
        text: str,
        categories: list[str],
        today,
        timezone: str,
    ) -> ParsedExpense:
        start = time.monotonic()
        parsed = self._fallback_provider.parse_expense(
            text=text,
            categories=categories,
            today=today,
            timezone=timezone,
        )
        elapsed_ms = int((time.monotonic() - start) * 1000)
        self._record_usage(
            user_id=user_id,
            feature="NLP_PARSE",
            provider=self._fallback_provider.provider_name,
            status="FALLBACK",
            latency_ms=elapsed_ms,
            model_name=parsed.model_name,
        )
        return parsed

    def parse_transaction(self, user_id: int, text: str) -> dict[str, Any]:
        """Doğal dil metnini ayrıştırır ve veritabanına işlem yazmadan önizleme döner."""
        user = self._user_repo.get_by_id(user_id)
        if user is None or not user.ai_enabled:
            raise AIDisabledError(
                "Yapay zeka özellikleri hesap ayarlarınızda kapalı. "
                "Ayarlardan etkinleştirebilir veya manuel harcama formunu kullanabilirsiniz."
            )

        user_categories = self._category_repo.list_for_user(user_id=user.id)
        expense_categories = [c for c in user_categories if c.type == "EXPENSE"]
        category_names = [c.name for c in expense_categories]

        today = TransactionFactory.resolve_transaction_date(user=user, tx_date=None)
        masked_text = mask_pii(text)
        warnings: list[str] = []

        if self._primary_provider.provider_name == "rule_based":
            parsed = self._run_fallback(
                user_id=user.id,
                text=masked_text,
                categories=category_names,
                today=today,
                timezone=user.timezone,
            )
            parsed_by = "rule_based"
        else:
            start = time.monotonic()
            try:
                parsed = self._primary_provider.parse_expense(
                    text=masked_text,
                    categories=category_names,
                    today=today,
                    timezone=user.timezone,
                )
                elapsed_ms = int((time.monotonic() - start) * 1000)
                self._record_usage(
                    user_id=user.id,
                    feature="NLP_PARSE",
                    provider=self._primary_provider.provider_name,
                    status="SUCCESS",
                    latency_ms=elapsed_ms,
                    model_name=parsed.model_name,
                    prompt_tokens=parsed.prompt_tokens,
                    completion_tokens=parsed.completion_tokens,
                )
                parsed_by = "gemini"
            except AIProviderTimeoutError as exc:
                elapsed_ms = int((time.monotonic() - start) * 1000)
                self._record_usage(
                    user_id=user.id,
                    feature="NLP_PARSE",
                    provider=self._primary_provider.provider_name,
                    status="TIMEOUT",
                    latency_ms=elapsed_ms,
                    error_code=exc.error_code,
                )
                parsed = self._run_fallback(
                    user_id=user.id,
                    text=masked_text,
                    categories=category_names,
                    today=today,
                    timezone=user.timezone,
                )
                parsed_by = "rule_based"
                warnings.append(
                    "Yapay zeka servisi zaman aşımına uğradı; kural tabanlı ayrıştırıcı kullanıldı."
                )
            except (AIProviderError, Exception) as exc:
                elapsed_ms = int((time.monotonic() - start) * 1000)
                error_code = (
                    exc.error_code
                    if isinstance(exc, AIProviderError)
                    else type(exc).__name__
                )
                self._record_usage(
                    user_id=user.id,
                    feature="NLP_PARSE",
                    provider=self._primary_provider.provider_name,
                    status="ERROR",
                    latency_ms=elapsed_ms,
                    error_code=error_code,
                )
                parsed = self._run_fallback(
                    user_id=user.id,
                    text=masked_text,
                    categories=category_names,
                    today=today,
                    timezone=user.timezone,
                )
                parsed_by = "rule_based"
                warnings.append(
                    "Yapay zeka servisi geçici olarak kullanılamıyor; kural tabanlı ayrıştırıcı kullanıldı."
                )

        if parsed.amount_kurus is None or parsed.amount_kurus <= 0:
            raise AmountNotParsedError("Tutar anlaşılamadı, lütfen düzeltin")

        matched_category_id: int | None = None
        if parsed.category_name:
            target = _normalize_tr(parsed.category_name.strip())
            for cat in expense_categories:
                if _normalize_tr(cat.name) == target:
                    matched_category_id = cat.id
                    break

        return {
            "amount_tl": TransactionFactory.kurus_to_tl(parsed.amount_kurus),
            "type": "EXPENSE",
            "category_id": matched_category_id,
            "date": parsed.date,
            "description": parsed.description,
            "parsed_by": parsed_by,
            "warnings": warnings,
        }
