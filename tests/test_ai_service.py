"""Phase 5 AI service tests using mock providers (no real API calls)."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from ai.providers.base_provider import AIProviderResult, BaseAIProvider
from ai_service import AIService, get_ai_service
from backend.core.config import Settings, get_settings
from backend.core.exceptions import AIServiceError
from models import AIUsageLog


class MockAIProvider(BaseAIProvider):
    def __init__(
        self,
        response_text: str = "",
        error: AIServiceError | None = None,
        provider_name: str = "mock-gemini",
        model_name: str = "mock-model-1",
    ) -> None:
        self.provider_name = provider_name
        self.model_name = model_name
        self.response_text = response_text
        self.error = error
        self.calls = 0

    def generate_with_metadata(
        self,
        prompt: str,
        system_instruction: str | None = None,
    ) -> AIProviderResult:
        self.calls += 1
        if self.error is not None:
            raise self.error
        return AIProviderResult(
            text=self.response_text,
            provider=self.provider_name,
            model_name=self.model_name,
            input_tokens=42,
            output_tokens=24,
        )


def _override_ai(client: TestClient, svc: AIService) -> None:
    client.app.dependency_overrides[get_ai_service] = lambda: svc


def test_ai_summarize_and_usage_logging(
    client: TestClient,
    db_session: Session,
    student_headers: dict[str, str],
) -> None:
    mock_json = json.dumps(
        {
            "summary": "Python değişkenleri veri saklar.",
            "key_concepts": ["int", "str"],
            "important_notes": ["Tip belirtmek zorunlu değil."],
            "learning_outcomes": ["Değişken tanımlayabilir."],
        }
    )
    _override_ai(client, AIService(providers=[MockAIProvider(response_text=mock_json)]))

    resp = client.post(
        "/api/v1/ai/summarize",
        headers=student_headers,
        json={"title": "Python", "content": "SECRET_STUDENT_NOTE_XYZ", "length": "short"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["summary"] == "Python değişkenleri veri saklar."
    assert data["provider"] == "mock-gemini"

    logs = list(db_session.scalars(select(AIUsageLog)).all())
    assert len(logs) == 1
    assert logs[0].feature == "summarize"
    assert logs[0].status == "success"
    assert logs[0].input_tokens == 42


def test_ai_generate_quiz_instructor_only_and_validates(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
) -> None:
    quiz_json = json.dumps(
        {
            "questions": [
                {
                    "question": "Python'da liste hangi sembolle tanımlanır?",
                    "options": ["{}", "[]", "()", "<>"],
                    "correct_answer": 1,
                    "explanation": "Listeler köşeli parantezle tanımlanır.",
                    "difficulty": "easy",
                }
            ]
        }
    )
    _override_ai(client, AIService(providers=[MockAIProvider(response_text=quiz_json)]))

    # Student forbidden
    assert (
        client.post(
            "/api/v1/ai/generate-quiz",
            headers=student_headers,
            json={"content": "Listeler dersi", "num_questions": 1},
        ).status_code
        == 403
    )

    resp = client.post(
        "/api/v1/ai/generate-quiz",
        headers=instructor_headers,
        json={"content": "Listeler dersi", "num_questions": 1},
    )
    assert resp.status_code == 200
    assert len(resp.json()["questions"]) == 1
    assert resp.json()["questions"][0]["correct_answer"] == 1


def test_ai_invalid_json_rejected(
    client: TestClient,
    instructor_headers: dict[str, str],
) -> None:
    _override_ai(client, AIService(providers=[MockAIProvider(response_text="NOT VALID JSON AT ALL")]))
    resp = client.post(
        "/api/v1/ai/generate-quiz",
        headers=instructor_headers,
        json={"content": "Ders içeriği", "num_questions": 2},
    )
    assert resp.status_code == 502
    assert resp.json()["error_code"] == "AI_INVALID_JSON"


def test_ai_missing_key_error_logged(
    client: TestClient,
    db_session: Session,
    student_headers: dict[str, str],
) -> None:
    empty_settings = Settings(gemini_api_key="", groq_api_key="", ai_provider="gemini")
    _override_ai(client, AIService(settings=empty_settings))
    resp = client.post(
        "/api/v1/ai/tutor",
        headers=student_headers,
        json={"question": "For döngüsü nedir?"},
    )
    assert resp.status_code == 503
    assert resp.json()["error_code"] == "AI_KEY_MISSING"

    logs = list(db_session.scalars(select(AIUsageLog)).all())
    assert len(logs) == 1
    assert logs[0].status == "error"


def test_ai_timeout_falls_back_to_second_provider(
    client: TestClient,
    student_headers: dict[str, str],
) -> None:
    primary = MockAIProvider(
        error=AIServiceError("timeout", status_code=504, error_code="AI_TIMEOUT"),
        provider_name="gemini",
    )
    secondary = MockAIProvider(
        response_text="For döngüsü koleksiyonlar üzerinde çalışır.",
        provider_name="groq",
        model_name="mock-groq",
    )
    _override_ai(client, AIService(providers=[primary, secondary]))

    resp = client.post(
        "/api/v1/ai/tutor",
        headers=student_headers,
        json={"question": "For ve while farkı nedir?"},
    )
    assert resp.status_code == 200
    assert resp.json()["provider"] == "groq"
    assert primary.calls == 1
    assert secondary.calls == 1


def test_ai_lesson_access_enforced_and_answer_analysis(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
    student2_headers: dict[str, str],
) -> None:
    course_id = client.post(
        "/api/v1/courses",
        headers=instructor_headers,
        json={"title": "AI Lesson", "status": "published"},
    ).json()["id"]
    lesson_id = client.post(
        f"/api/v1/courses/{course_id}/lessons",
        headers=instructor_headers,
        json={"title": "Prompting", "content": "Prompt engineering temelleri", "position": 1},
    ).json()["id"]

    _override_ai(
        client,
        AIService(
            providers=[
                MockAIProvider(
                    response_text=json.dumps(
                        {
                            "score": 85,
                            "strengths": ["Net ifade"],
                            "improvements": ["Örnek eklenebilir"],
                            "feedback": "İyi yanıt.",
                        }
                    )
                )
            ]
        ),
    )

    # Unenrolled student cannot query tutor on protected lesson
    assert (
        client.post(
            "/api/v1/ai/tutor",
            headers=student2_headers,
            json={"question": "Bu derste ne var?", "lesson_id": lesson_id},
        ).status_code
        == 403
    )

    # Answer analysis works
    analysis = client.post(
        "/api/v1/ai/analyze-answer",
        headers=student_headers,
        json={
            "question": "Prompt nedir?",
            "reference_answer": "Modele verilen talimattır.",
            "student_answer": "Yapay zekaya verilen komuttur.",
        },
    )
    assert analysis.status_code == 200
    assert analysis.json()["score"] == 85


def test_ai_rate_limiting(
    client: TestClient,
    student_headers: dict[str, str],
) -> None:
    _override_ai(client, AIService(providers=[MockAIProvider(response_text="Yanıt")]))
    limit = get_settings().ai_rate_limit_max
    for _ in range(limit):
        resp = client.post(
            "/api/v1/ai/tutor",
            headers=student_headers,
            json={"question": "Soru"},
        )
        assert resp.status_code == 200
    blocked = client.post(
        "/api/v1/ai/tutor",
        headers=student_headers,
        json={"question": "Limit aşımı"},
    )
    assert blocked.status_code == 429
