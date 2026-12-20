"""Groq provider using the official groq SDK."""

from __future__ import annotations

from ai.providers.base_provider import AIProviderResult, BaseAIProvider
from ai.providers.gemini_provider import _translate_provider_error
from backend.core.exceptions import AIServiceError


class GroqProvider(BaseAIProvider):
    """Groq LLM adapter implementing BaseAIProvider."""

    provider_name = "groq"

    def __init__(self, api_key: str, model_name: str, timeout_seconds: int = 30) -> None:
        self.api_key = api_key
        self.model_name = model_name
        self.timeout_seconds = timeout_seconds

    def generate_with_metadata(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ) -> AIProviderResult:
        if not self.api_key or self.api_key == "your_groq_api_key":
            raise AIServiceError(
                "Groq API key is not configured.",
                status_code=503,
                error_code="AI_KEY_MISSING",
            )
        try:
            from groq import Groq

            client = Groq(api_key=self.api_key, timeout=float(self.timeout_seconds))
            messages: list[dict[str, str]] = []
            if system_instruction:
                messages.append({"role": "system", "content": system_instruction})
            messages.append({"role": "user", "content": prompt})

            completion = client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=0.3,
            )
            content = ""
            if completion.choices and completion.choices[0].message:
                content = (completion.choices[0].message.content or "").strip()
            if not content:
                raise AIServiceError(
                    "Groq returned an empty response.",
                    status_code=502,
                    error_code="AI_EMPTY_RESPONSE",
                )
            usage = getattr(completion, "usage", None)
            input_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
            output_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
            return AIProviderResult(
                text=content,
                provider=self.provider_name,
                model_name=self.model_name,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
            )
        except AIServiceError:
            raise
        except Exception as exc:
            raise _translate_provider_error("Groq", exc) from exc
