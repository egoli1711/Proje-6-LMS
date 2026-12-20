"""Pydantic schemas for AI endpoints and structured LLM outputs."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

SummaryLength = Literal["short", "medium", "detailed"]
StudentLevel = Literal["beginner", "intermediate", "advanced"]
DifficultyLevel = Literal["easy", "medium", "hard"]


class SummarizeRequest(BaseModel):
    lesson_id: int | None = None
    title: str | None = Field(default=None, max_length=200)
    content: str | None = Field(default=None, max_length=50000)
    length: SummaryLength = "medium"
    level: StudentLevel = "beginner"


class SummarizePayload(BaseModel):
    summary: str = Field(..., min_length=1)
    key_concepts: list[str] = Field(default_factory=list)
    important_notes: list[str] = Field(default_factory=list)
    learning_outcomes: list[str] = Field(default_factory=list)


class SummarizeResponse(SummarizePayload):
    provider: str
    model_name: str


class GenerateQuizRequest(BaseModel):
    lesson_id: int | None = None
    content: str | None = Field(default=None, max_length=50000)
    num_questions: int = Field(default=5, ge=1, le=15)
    difficulty: DifficultyLevel = "medium"
    language: str = Field(default="Turkish", min_length=2, max_length=40)


class GeneratedQuestionItem(BaseModel):
    question: str = Field(..., min_length=3)
    options: list[str] = Field(..., min_length=2, max_length=6)
    correct_answer: int = Field(..., ge=0)
    explanation: str = Field(default="")
    difficulty: str = Field(default="medium")

    @model_validator(mode="after")
    def validate_correct_index(self) -> GeneratedQuestionItem:
        if not self.question.strip():
            raise ValueError("Question text cannot be empty.")
        if self.correct_answer >= len(self.options):
            raise ValueError("correct_answer must point to a valid option index.")
        if any(not opt.strip() for opt in self.options):
            raise ValueError("Options cannot be empty.")
        return self


class GeneratedQuizPayload(BaseModel):
    questions: list[GeneratedQuestionItem] = Field(..., min_length=1)


class GenerateQuizResponse(GeneratedQuizPayload):
    provider: str
    model_name: str
    advisory_note: str = (
        "AI tarafından üretilen sorular yayınlanmadan önce eğitmen tarafından kontrol edilmelidir."
    )


class AnalyzeAnswerRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=3000)
    reference_answer: str = Field(..., min_length=1, max_length=5000)
    student_answer: str = Field(..., min_length=1, max_length=5000)
    criteria: str = Field(default="", max_length=2000)


class AnalyzeAnswerPayload(BaseModel):
    score: int = Field(..., ge=0, le=100)
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    feedback: str = Field(..., min_length=1)


class AnalyzeAnswerResponse(AnalyzeAnswerPayload):
    provider: str
    model_name: str
    advisory_note: str = (
        "AI değerlendirmesi öneri niteliğindedir; kritik notlandırmalarda eğitmen onayı gereklidir."
    )


class TutorRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=4000)
    lesson_id: int | None = None
    level: StudentLevel = "beginner"


class TutorResponse(BaseModel):
    answer: str
    provider: str
    model_name: str
    lesson_id: int | None = None
    lesson_title: str | None = None
    source_disclaimer: str = (
        "Bu yanıt yapay zeka tarafından üretilmiştir ve resmi ders kaynağı yerine geçmez."
    )


class AIUsageLogItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    feature: str
    provider: str
    model_name: str
    input_tokens: int
    output_tokens: int
    status: str
    created_at: datetime


class AIUsageSummaryResponse(BaseModel):
    total_requests: int
    success_count: int
    error_count: int
    total_input_tokens: int
    total_output_tokens: int
    by_feature: dict[str, int]
    by_provider: dict[str, int]
    recent_logs: list[AIUsageLogItem]
