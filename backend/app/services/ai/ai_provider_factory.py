"""AI sağlayıcı fabrikası (AIProviderFactory - ADR-05, 03-class.md)."""

from app.services.ai.gemini_provider import GeminiProvider
from app.services.ai.llm_provider import LLMProvider
from app.services.ai.rule_based_provider import RuleBasedProvider


class AIProviderFactory:
    """Konfigürasyona göre ana (Gemini veya RuleBased) ve yedek sağlayıcı üretir."""

    @staticmethod
    def create_primary(
        api_key: str | None,
        model_name: str = "gemini-3.5-flash-lite",
        timeout_sec: int = 10,
    ) -> LLMProvider:
        """API anahtarı tanımlıysa GeminiProvider, değilse doğrudan RuleBasedProvider döner."""
        cleaned_key = (api_key or "").strip()
        if not cleaned_key:
            return RuleBasedProvider()
        return GeminiProvider(
            api_key=cleaned_key,
            model_name=model_name,
            timeout_sec=timeout_sec,
        )

    @staticmethod
    def create_fallback() -> LLMProvider:
        """Her zaman ağ bağımlılığı olmayan RuleBasedProvider yedeğini döner."""
        return RuleBasedProvider()
