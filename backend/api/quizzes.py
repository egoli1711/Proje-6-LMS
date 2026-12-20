"""Quiz API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.core.dependencies import get_current_user, require_roles
from backend.schemas.quiz import (
    QuizAttemptResultResponse,
    QuizCreate,
    QuizDetailResponse,
    QuizSubmitRequest,
    QuizSummaryResponse,
)
from backend.services.quiz_service import (
    create_quiz,
    get_my_attempts,
    get_quiz_detail,
    get_quiz_results,
    list_course_quizzes,
    submit_quiz,
)
from database import get_db
from models import User

router = APIRouter(tags=["Quizzes"])


@router.get(
    "/courses/{course_id}/quizzes",
    response_model=list[QuizSummaryResponse],
    summary="List quizzes belonging to a course",
)
def get_quizzes_for_course(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[QuizSummaryResponse]:
    return list_course_quizzes(db, course_id, current_user)


@router.get(
    "/quizzes/my-attempts",
    response_model=list[QuizAttemptResultResponse],
    summary="List current user's quiz attempt history",
)
def read_my_attempts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[QuizAttemptResultResponse]:
    return get_my_attempts(db, current_user)


@router.post(
    "/quizzes",
    response_model=QuizDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a quiz with questions (instructor/admin)",
)
def create_new_quiz(
    payload: QuizCreate,
    current_user: User = Depends(require_roles("instructor", "admin")),
    db: Session = Depends(get_db),
) -> QuizDetailResponse:
    return create_quiz(db, payload, current_user)


@router.get(
    "/quizzes/{quiz_id}",
    response_model=QuizDetailResponse,
    summary="Get quiz details and questions",
)
def read_quiz(
    quiz_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuizDetailResponse:
    return get_quiz_detail(db, quiz_id, current_user)


@router.post(
    "/quizzes/{quiz_id}/submit",
    response_model=QuizAttemptResultResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit quiz answers and compute score",
)
def submit_quiz_answers(
    quiz_id: int,
    payload: QuizSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuizAttemptResultResponse:
    return submit_quiz(db, quiz_id, payload, current_user)


@router.get(
    "/quizzes/{quiz_id}/results",
    response_model=list[QuizAttemptResultResponse],
    summary="Get quiz attempt results (own for students, all for owner/admin)",
)
def read_quiz_results(
    quiz_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[QuizAttemptResultResponse]:
    return get_quiz_results(db, quiz_id, current_user)
