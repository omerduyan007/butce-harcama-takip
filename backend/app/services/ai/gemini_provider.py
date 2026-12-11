"""Gemini API sağlayıcı gerçeklemesi (GeminiProvider - ADR-03, ADR-06, NFR-05)."""

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from datetime import date
from decimal import Decimal, InvalidOperation
import json
import logging

from google import genai
from google.genai import types
from pydantic import BaseModel, Field, ValidationError

from app.services.ai.llm_provider import (
    AIProviderError,
    AIProviderTimeoutError,
    LLMProvider,
    ParsedExpense,
)
from app.services.transaction_factory import (
    TransactionFactory,
    TransactionValidationError,
)

logger = logging.getLogger(__name__)


class _GeminiExpenseOutput(BaseModel):
    """Gemini structured JSON yanıtı doğrulama şeması."""

    amount_tl: str | None = Field(
        default=None,
        description="TL cinsinden tutar (ör. '250.50'), tutar yoksa null",
    )
    category_name: str | None = Field(
        default=None,
        description="Verilen listeden en uygun kategori adı, emin değilse null",
    )
    date: str | None = Field(
        default=None,
        description="YYYY-MM-DD formatında işlem tarihi",
    )
    description: str = Field(
        default="",
        description="Kısa Türkçe harcama açıklaması",
    )
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)


class _GeminiCategoryOutput(BaseModel):
    """Kategori önerisi structured JSON yanıt şeması."""

    category_name: str | None = None


class GeminiProvider(LLMProvider):
    """google-genai SDK ile Gemini çağrısı yapan sağlayıcı. Yedek sağlayıcıyı bilmez."""

    provider_name: str = "gemini"

    def __init__(
        self,
        api_key: str,
        model_name: str = "gemini-3.5-flash-lite",
        timeout_sec: int = 10,
    ) -> None:
        if not api_key:
            raise AIProviderError(
                "Gemini API anahtarı yapılandırılmamış.",
                error_code="MISSING_API_KEY",
            )
        self._api_key = api_key
        self._model_name = model_name
        self._timeout_sec = timeout_sec

    def _call_gemini(
        self,
        prompt: str,
        response_schema: type[BaseModel],
    ) -> tuple[str, int, int]:
        """Belirlenen timeout_sec içinde Gemini'ye yapılandırılmış JSON isteği gönderir."""

        def _invoke():
            client = genai.Client(
                api_key=self._api_key,
                http_options=types.HttpOptions(timeout=self._timeout_sec * 1000),
            )
            return client.models.generate_content(
                model=self._model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=response_schema,
                    temperature=0.1,
                ),
            )

        executor = ThreadPoolExecutor(max_workers=1)
        future = executor.submit(_invoke)
        try:
            response = future.result(timeout=self._timeout_sec)
        except FuturesTimeoutError as exc:
            future.cancel()
            executor.shutdown(wait=False, cancel_futures=True)
            raise AIProviderTimeoutError(
                f"Gemini API {self._timeout_sec} saniye içinde yanıt vermedi."
            ) from exc
        except TimeoutError as exc:
            executor.shutdown(wait=False, cancel_futures=True)
            raise AIProviderTimeoutError(
                f"Gemini API {self._timeout_sec} saniye içinde yanıt vermedi."
            ) from exc
        except Exception as exc:
            executor.shutdown(wait=False, cancel_futures=True)
            error_type = type(exc).__name__
            logger.warning("Gemini API çağrısı başarısız oldu (%s).", error_type)
            raise AIProviderError(
                "Gemini API isteği başarısız oldu.",
                error_code=error_type,
            ) from exc
        else:
            executor.shutdown(wait=False)

        raw_text = getattr(response, "text", None) or ""
        usage = getattr(response, "usage_metadata", None)
        prompt_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
        completion_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)
        return raw_text, prompt_tokens, completion_tokens

    def parse_expense(
        self,
        text: str,
        categories: list[str],
        today: date,
        timezone: str,
    ) -> ParsedExpense:
        categories_str = ", ".join(categories) if categories else "Market, Fatura, Ulaşım, Eğlence, Sağlık, Diğer"
        prompt = (
            "Aşağıdaki Türkçe harcama metnini ayrıştır ve yalnızca istenen JSON şemasını dön.\n"
            f"Bugünün tarihi ({timezone}): {today.isoformat()}\n"
            f"Kullanılabilir kategoriler: {categories_str}\n"
            "Kurallar:\n"
            "- Tutar bulunamazsa amount_tl null olsun; varsa nokta ondalıklı metin yaz (ör. '250.50').\n"
            "- Göreli tarihleri ('dün', 'bugün', 'evvelsi gün') YYYY-MM-DD tarihine çevir.\n"
            "- category_name yalnızca verilen kategori listesinden seçilsin, eşleşmiyorsa null olsun.\n"
            f"Metin: {text}"
        )

        raw_text, prompt_tokens, completion_tokens = self._call_gemini(
            prompt=prompt,
            response_schema=_GeminiExpenseOutput,
        )

        try:
            payload = _GeminiExpenseOutput.model_validate(json.loads(raw_text))
        except (json.JSONDecodeError, ValidationError, TypeError) as exc:
            raise AIProviderError(
                "Gemini yanıtı beklenen JSON şemasına uymuyor.",
                error_code="INVALID_SCHEMA",
            ) from exc

        amount_kurus: int | None = None
        if payload.amount_tl is not None and payload.amount_tl.strip():
            try:
                normalized_amount = payload.amount_tl.strip().replace(",", ".")
                amount_kurus = TransactionFactory.tl_to_kurus(Decimal(normalized_amount))
            except (InvalidOperation, TransactionValidationError, ValueError):
                amount_kurus = None

        parsed_date = today
        if payload.date:
            try:
                parsed_date = date.fromisoformat(payload.date.strip())
            except ValueError:
                parsed_date = today

        return ParsedExpense(
            amount_kurus=amount_kurus,
            category_name=payload.category_name,
            date=parsed_date,
            description=(payload.description or text).strip(),
            confidence=payload.confidence,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            model_name=self._model_name,
        )

    def suggest_category(
        self,
        description: str,
        categories: list[str],
    ) -> str | None:
        categories_str = ", ".join(categories) if categories else "Diğer"
        prompt = (
            "Aşağıdaki harcama açıklaması için verilen listeden en uygun tek kategori adını JSON olarak dön.\n"
            f"Kategoriler: {categories_str}\n"
            f"Açıklama: {description}"
        )

        raw_text, _, _ = self._call_gemini(
            prompt=prompt,
            response_schema=_GeminiCategoryOutput,
        )
        try:
            payload = _GeminiCategoryOutput.model_validate(json.loads(raw_text))
        except (json.JSONDecodeError, ValidationError, TypeError) as exc:
            raise AIProviderError(
                "Gemini kategori önerisi şeması doğrulanamadı.",
                error_code="INVALID_SCHEMA",
            ) from exc
        return payload.category_name
