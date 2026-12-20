"""Abstract base interface for LLM providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(slots=True)
class AIProviderResult:
    """Normalized response returned by every AI provider implementation."""

    text: str
    provider: str
    model_name: str
    input_tokens: int = 0
    output_tokens: int = 0


class BaseAIProvider(ABC):
    """Common provider contract implemented by Gemini, Groq, and test mocks."""

    provider_name: str = "base"
    model_name: str = ""

    def generate(self, prompt: str) -> str:
        """Generate text for a single prompt."""
        return self.generate_with_metadata(prompt).text

    @abstractmethod
    def generate_with_metadata(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ) -> AIProviderResult:
        """Generate text along with provider/model/token metadata."""
        raise NotImplementedError
