"""AI service facade coordinating Gemini/Groq providers, validation, fallback, and logging."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ai.prompts.feedback_prompt import FEEDBACK_SYSTEM_INSTRUCTION, build_feedback_prompt
from ai.prompts.quiz_prompt import QUIZ_SYSTEM_INSTRUCTION, build_quiz_prompt
from ai.prompts.summary_prompt import SUMMARY_SYSTEM_INSTRUCTION, build_summary_prompt
from ai.prompts.tutor_prompt import TUTOR_SYSTEM_INSTRUCTION, build_tutor_prompt
from ai.providers.base_provider import AIProviderResult, BaseAIProvider
from ai.providers.gemini_provider import GeminiProvider
from ai.providers.groq_provider import GroqProvider
from ai.utils.response_parser import parse_and_validate
from ai.utils.token_tracker import estimate_tokens, record_ai_usage
from backend.core.config import Settings, get_settings
from backend.core.exceptions import AIServiceError
from backend.schemas.ai import (
    AnalyzeAnswerPayload,
    AnalyzeAnswerResponse,
    GeneratedQuizPayload,
    GenerateQuizResponse,
    SummarizePayload,
    SummarizeResponse,
    TutorResponse,
)


class AIService:
    """Central AI orchestration layer with provider fallback and usage tracking."""

    def __init__(
        self,
        settings: Settings | None = None,
        providers: list[BaseAIProvider] | None = None,
    ) -> None:
        self._uses_default_settings = settings is None
        self.settings = settings or get_settings()
        self._explicit_providers = providers

    def _build_provider(self, provider_name: str) -> BaseAIProvider:
        name = provider_name.lower()
        model = self.settings.get_provider_model(name)
        if name == "groq":
            return GroqProvider(
                api_key=self.settings.groq_api_key,
                model_name=model,
                timeout_seconds=self.settings.ai_timeout_seconds,
            )
        return GeminiProvider(
            api_key=self.settings.gemini_api_key,
            model_name=model,
            timeout_seconds=self.settings.ai_timeout_seconds,
        )

    def _resolve_providers(self) -> list[BaseAIProvider]:
        if self._explicit_providers is not None:
            return list(self._explicit_providers)

        # If running with cached default settings and no AI key is present yet,
        # refresh once so newly edited .env keys work without restarting uvicorn.
        if (
            self._uses_default_settings
            and not self.settings.is_provider_configured("gemini")
            and not self.settings.is_provider_configured("groq")
        ):
            get_settings.cache_clear()
            self.settings = get_settings()

        primary = self.settings.ai_provider if self.settings.ai_provider in ("gemini", "groq") else "gemini"
        secondary = "groq" if primary == "gemini" else "gemini"

        ordered: list[BaseAIProvider] = []
        if self.settings.is_provider_configured(primary):
            ordered.append(self._build_provider(primary))
        if self.settings.is_provider_configured(secondary):
            ordered.append(self._build_provider(secondary))

        if not ordered:
            # Return primary unconfigured provider so consistent AI_KEY_MISSING error is raised & logged
            ordered.append(self._build_provider(primary))
        return ordered

    def _generate_with_fallback(
        self,
        db: Session,
        *,
        user_id: int,
        feature: str,
        prompt: str,
        system_instruction: str,
    ) -> AIProviderResult:
        providers = self._resolve_providers()
        last_error: AIServiceError | None = None

        for provider in providers:
            try:
                result = provider.generate_with_metadata(prompt, system_instruction=system_instruction)
                in_tokens = result.input_tokens or estimate_tokens(prompt)
                out_tokens = result.output_tokens or estimate_tokens(result.text)
                record_ai_usage(
                    db,
                    user_id=user_id,
                    feature=feature,
                    provider=result.provider,
                    model_name=result.model_name,
                    input_tokens=in_tokens,
                    output_tokens=out_tokens,
                    status="success",
                )
                return result
            except AIServiceError as exc:
                last_error = exc
                record_ai_usage(
                    db,
                    user_id=user_id,
                    feature=feature,
                    provider=provider.provider_name,
                    model_name=provider.model_name or self.settings.get_provider_model(provider.provider_name),
                    input_tokens=estimate_tokens(prompt),
                    output_tokens=0,
                    status="error",
                )
            except Exception as exc:
                last_error = AIServiceError(
                    "Unexpected AI provider failure.",
                    status_code=502,
                    error_code="AI_PROVIDER_ERROR",
                )
                record_ai_usage(
                    db,
                    user_id=user_id,
                    feature=feature,
                    provider=provider.provider_name,
                    model_name=provider.model_name or "unknown",
                    input_tokens=estimate_tokens(prompt),
                    output_tokens=0,
                    status="error",
                )

        if last_error is not None:
            raise last_error
        raise AIServiceError("No AI provider is configured.", status_code=503, error_code="AI_KEY_MISSING")

    def summarize_lesson(
        self,
        db: Session,
        *,
        user_id: int,
        title: str,
        content: str,
        length: str = "medium",
        level: str = "beginner",
    ) -> SummarizeResponse:
        prompt = build_summary_prompt(title=title, content=content, length=length, level=level)
        result = self._generate_with_fallback(
            db,
            user_id=user_id,
            feature="summarize",
            prompt=prompt,
            system_instruction=SUMMARY_SYSTEM_INSTRUCTION,
        )
        parsed = parse_and_validate(result.text, SummarizePayload)
        return SummarizeResponse(
            **parsed.model_dump(),
            provider=result.provider,
            model_name=result.model_name,
        )

    def generate_quiz(
        self,
        db: Session,
        *,
        user_id: int,
        content: str,
        num_questions: int = 5,
        difficulty: str = "medium",
        language: str = "Turkish",
    ) -> GenerateQuizResponse:
        prompt = build_quiz_prompt(
            content=content,
            num_questions=num_questions,
            difficulty=difficulty,
            language=language,
        )
        result = self._generate_with_fallback(
            db,
            user_id=user_id,
            feature="generate_quiz",
            prompt=prompt,
            system_instruction=QUIZ_SYSTEM_INSTRUCTION,
        )
        parsed = parse_and_validate(result.text, GeneratedQuizPayload)
        return GenerateQuizResponse(
            questions=parsed.questions[:num_questions],
            provider=result.provider,
            model_name=result.model_name,
        )

    def analyze_answer(
        self,
        db: Session,
        *,
        user_id: int,
        question: str,
        reference_answer: str,
        student_answer: str,
        criteria: str = "",
    ) -> AnalyzeAnswerResponse:
        prompt = build_feedback_prompt(
            question=question,
            reference_answer=reference_answer,
            student_answer=student_answer,
            criteria=criteria,
        )
        result = self._generate_with_fallback(
            db,
            user_id=user_id,
            feature="analyze_answer",
            prompt=prompt,
            system_instruction=FEEDBACK_SYSTEM_INSTRUCTION,
        )
        parsed = parse_and_validate(result.text, AnalyzeAnswerPayload)
        return AnalyzeAnswerResponse(
            **parsed.model_dump(),
            provider=result.provider,
            model_name=result.model_name,
        )

    def tutor_chat(
        self,
        db: Session,
        *,
        user_id: int,
        question: str,
        lesson_id: int | None = None,
        lesson_title: str | None = None,
        lesson_content: str | None = None,
        level: str = "beginner",
    ) -> TutorResponse:
        prompt = build_tutor_prompt(
            question=question,
            lesson_title=lesson_title,
            lesson_content=lesson_content,
            level=level,
        )
        result = self._generate_with_fallback(
            db,
            user_id=user_id,
            feature="tutor",
            prompt=prompt,
            system_instruction=TUTOR_SYSTEM_INSTRUCTION,
        )
        return TutorResponse(
            answer=result.text,
            provider=result.provider,
            model_name=result.model_name,
            lesson_id=lesson_id,
            lesson_title=lesson_title,
        )


def get_ai_service() -> AIService:
    """FastAPI dependency returning the configured AIService instance."""
    return AIService()
