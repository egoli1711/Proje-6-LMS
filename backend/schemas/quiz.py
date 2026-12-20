"""Pydantic schemas for quizzes, questions, submissions, and results."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, model_validator


class QuestionCreate(BaseModel):
    question_text: str = Field(..., min_length=3, max_length=2000)
    question_type: str = Field(default="multiple_choice", max_length=30)
    options: list[str] = Field(..., min_length=2, max_length=6)
    correct_answer: int = Field(..., ge=0)
    explanation: str = Field(default="", max_length=2000)
    points: int = Field(default=1, ge=1, le=100)

    @model_validator(mode="after")
    def validate_options(self) -> QuestionCreate:
        if self.correct_answer >= len(self.options):
            raise ValueError("correct_answer index must be within options range.")
        if any(not opt.strip() for opt in self.options):
            raise ValueError("Question options cannot be empty.")
        return self


class QuizCreate(BaseModel):
    course_id: int
    lesson_id: int | None = None
    title: str = Field(..., min_length=3, max_length=200)
    is_ai_generated: bool = False
    questions: list[QuestionCreate] = Field(..., min_length=1, max_length=50)


class QuestionResponse(BaseModel):
    id: int
    question_text: str
    question_type: str
    options: list[str]
    points: int
    correct_answer: int | None = None
    explanation: str | None = None


class QuizSummaryResponse(BaseModel):
    id: int
    course_id: int
    course_title: str
    lesson_id: int | None
    title: str
    created_by: int
    is_ai_generated: bool
    question_count: int
    created_at: datetime


class QuizDetailResponse(BaseModel):
    id: int
    course_id: int
    course_title: str
    lesson_id: int | None
    title: str
    created_by: int
    is_ai_generated: bool
    created_at: datetime
    questions: list[QuestionResponse]


class QuizSubmitRequest(BaseModel):
    answers: dict[str, int | str] = Field(
        ...,
        description="Mapping of question_id (as string or int key) to selected option index",
    )


class GradedAnswerResponse(BaseModel):
    question_id: int
    question_text: str
    student_answer: str
    correct_answer: int
    correct_answer_text: str
    is_correct: bool
    earned_points: int
    max_points: int
    explanation: str
    ai_feedback: str | None = None


class QuizAttemptResultResponse(BaseModel):
    attempt_id: int
    quiz_id: int
    quiz_title: str
    course_id: int
    course_title: str
    user_id: int
    user_name: str
    score: int
    max_score: int
    percentage: float
    completed_at: datetime
    answers: list[GradedAnswerResponse] = Field(default_factory=list)
