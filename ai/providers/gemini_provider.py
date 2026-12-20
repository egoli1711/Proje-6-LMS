"""Google Gemini provider using the official google-genai SDK."""

from __future__ import annotations

from ai.providers.base_provider import AIProviderResult, BaseAIProvider
from backend.core.exceptions import AIServiceError


def _translate_provider_error(provider: str, exc: Exception) -> AIServiceError:
    msg = str(exc).lower()
    if "timeout" in msg or "timed out" in msg or "deadline" in msg:
        return AIServiceError(
            f"{provider} request timed out. Please try again.",
            status_code=504,
            error_code="AI_TIMEOUT",
        )
    if "api key" in msg or "unauthorized" in msg or "401" in msg or "invalid_api_key" in msg:
        return AIServiceError(
            f"{provider} API key is invalid or missing.",
            status_code=503,
            error_code="AI_INVALID_KEY",
        )
    if "quota" in msg or "rate" in msg or "429" in msg or "resource_exhausted" in msg:
        return AIServiceError(
            f"{provider} quota or rate limit exceeded. Please try again later.",
            status_code=503,
            error_code="AI_QUOTA_EXCEEDED",
        )
    if "not found" in msg or "model" in msg and "unavailable" in msg:
        return AIServiceError(
            f"Configured {provider} model is unavailable.",
            status_code=503,
            error_code="AI_MODEL_UNAVAILABLE",
        )
    return AIServiceError(
        f"{provider} service encountered an error. Please try again later.",
        status_code=502,
        error_code="AI_PROVIDER_ERROR",
    )


class GeminiProvider(BaseAIProvider):
    """Gemini LLM adapter implementing BaseAIProvider."""

    provider_name = "gemini"

    def __init__(self, api_key: str, model_name: str, timeout_seconds: int = 30) -> None:
        self.api_key = api_key
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds

    def generate_with_metadata(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ) -> AIProviderResult:
        if not self.api_key or self.api_key == "your_gemini_api_key":
            raise AIServiceError(
                "Gemini API key is not configured.",
                status_code=503,
                error_code="AI_KEY_MISSING",
            )
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=self.api_key)
            config = types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.3,
            )
            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=config,
            )
            text = (response.text or "").strip()
            usage = getattr(response, "usage_metadata", None)
            input_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
            output_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)
            if not text:
                raise AIServiceError(
                    "Gemini returned an empty response.",
                    status_code=502,
                    error_code="AI_EMPTY_RESPONSE",
                )
            return AIProviderResult(
                text=text,
                provider=self.provider_name,
                model_name=self.model_name,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
            )
        except AIServiceError:
            raise
        except Exception as exc:
            raise _translate_provider_error("Gemini", exc) from exc
