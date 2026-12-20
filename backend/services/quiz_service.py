"""Business logic for quiz creation, grading, and result privacy."""

from __future__ import annotations

import json

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.core.exceptions import BadRequestError, ForbiddenError, NotFoundError
from backend.schemas.quiz import (
    GradedAnswerResponse,
    QuestionResponse,
    QuizAttemptResultResponse,
    QuizCreate,
    QuizDetailResponse,
    QuizSubmitRequest,
    QuizSummaryResponse,
)
from backend.services.course_service import ensure_course_owner_or_admin, get_course_or_404
from backend.services.lesson_service import is_user_enrolled
from models import Course, Lesson, Question, Quiz, QuizAnswer, QuizAttempt, User, utcnow


def _get_quiz_or_404(db: Session, quiz_id: int) -> Quiz:
    stmt = select(Quiz).options(joinedload(Quiz.questions)).where(Quiz.id == quiz_id)
    quiz = db.scalars(stmt).unique().first()
    if quiz is None:
        raise NotFoundError("Quiz not found.", "QUIZ_NOT_FOUND")
    return quiz


def _ensure_quiz_access(db: Session, quiz: Quiz, course: Course, user: User) -> bool:
    """Return True if user is owner/admin, False if enrolled student; raise 403 otherwise."""
    if user.role == "admin" or course.instructor_id == user.id:
        return True
    if course.status != "published":
        raise ForbiddenError("This quiz is not currently available.", "QUIZ_FORBIDDEN")
    if not is_user_enrolled(db, user.id, course.id):
        raise ForbiddenError(
            "You must be enrolled in this course to access its quizzes.",
            "ENROLLMENT_REQUIRED",
        )
    return False


def create_quiz(db: Session, payload: QuizCreate, current_user: User) -> QuizDetailResponse:
    course = get_course_or_404(db, payload.course_id)
    ensure_course_owner_or_admin(course, current_user)

    if payload.lesson_id is not None:
        lesson = db.get(Lesson, payload.lesson_id)
        if lesson is None or lesson.course_id != course.id:
            raise BadRequestError("Specified lesson does not belong to this course.", "INVALID_LESSON")

    quiz = Quiz(
        course_id=course.id,
        lesson_id=payload.lesson_id,
        title=payload.title.strip(),
        created_by=current_user.id,
        is_ai_generated=payload.is_ai_generated,
    )
    db.add(quiz)
    db.flush()

    for item in payload.questions:
        db.add(
            Question(
                quiz_id=quiz.id,
                question_text=item.question_text.strip(),
                question_type=item.question_type,
                options_json=json.dumps([opt.strip() for opt in item.options], ensure_ascii=False),
                correct_answer=str(item.correct_answer),
                explanation=item.explanation.strip(),
                points=item.points,
            )
        )

    db.commit()
    return get_quiz_detail(db, quiz.id, current_user)


def list_course_quizzes(
    db: Session,
    course_id: int,
    current_user: User,
) -> list[QuizSummaryResponse]:
    course = get_course_or_404(db, course_id)
    is_owner_or_admin = current_user.role == "admin" or course.instructor_id == current_user.id
    if not is_owner_or_admin:
        if course.status != "published" or not is_user_enrolled(db, current_user.id, course.id):
            raise ForbiddenError(
                "You must be enrolled in this course to view quizzes.",
                "ENROLLMENT_REQUIRED",
            )

    stmt = (
        select(Quiz)
        .options(joinedload(Quiz.questions))
        .where(Quiz.course_id == course_id)
        .order_by(Quiz.created_at.desc(), Quiz.id.desc())
    )
    quizzes = list(db.scalars(stmt).unique().all())
    return [
        QuizSummaryResponse(
            id=q.id,
            course_id=q.course_id,
            course_title=course.title,
            lesson_id=q.lesson_id,
            title=q.title,
            created_by=q.created_by,
            is_ai_generated=q.is_ai_generated,
            question_count=len(q.questions),
            created_at=q.created_at,
        )
        for q in quizzes
    ]


def get_quiz_detail(db: Session, quiz_id: int, current_user: User) -> QuizDetailResponse:
    quiz = _get_quiz_or_404(db, quiz_id)
    course = get_course_or_404(db, quiz.course_id)
    is_owner_or_admin = _ensure_quiz_access(db, quiz, course, current_user)

    questions_out: list[QuestionResponse] = []
    for q in quiz.questions:
        options = json.loads(q.options_json) if q.options_json else []
        questions_out.append(
            QuestionResponse(
                id=q.id,
                question_text=q.question_text,
                question_type=q.question_type,
                options=options,
                points=q.points,
                # Never leak correct answers or explanations to students before submission
                correct_answer=int(q.correct_answer) if is_owner_or_admin else None,
                explanation=q.explanation if is_owner_or_admin else None,
            )
        )

    return QuizDetailResponse(
        id=quiz.id,
        course_id=quiz.course_id,
        course_title=course.title,
        lesson_id=quiz.lesson_id,
        title=quiz.title,
        created_by=quiz.created_by,
        is_ai_generated=quiz.is_ai_generated,
        created_at=quiz.created_at,
        questions=questions_out,
    )


def submit_quiz(
    db: Session,
    quiz_id: int,
    payload: QuizSubmitRequest,
    current_user: User,
) -> QuizAttemptResultResponse:
    quiz = _get_quiz_or_404(db, quiz_id)
    course = get_course_or_404(db, quiz.course_id)
    _ensure_quiz_access(db, quiz, course, current_user)

    if not quiz.questions:
        raise BadRequestError("Quiz has no questions to grade.", "EMPTY_QUIZ")

    now = utcnow()
    attempt = QuizAttempt(
        quiz_id=quiz.id,
        user_id=current_user.id,
        score=0,
        max_score=0,
        started_at=now,
        completed_at=now,
    )
    db.add(attempt)
    db.flush()

    total_score = 0
    max_score = 0
    graded_items: list[GradedAnswerResponse] = []

    for q in quiz.questions:
        options: list[str] = json.loads(q.options_json) if q.options_json else []
        correct_idx = int(q.correct_answer)
        correct_text = options[correct_idx] if 0 <= correct_idx < len(options) else q.correct_answer

        raw_answer = payload.answers.get(str(q.id), payload.answers.get(q.id))  # type: ignore[arg-type]
        student_answer_str = "" if raw_answer is None else str(raw_answer).strip()
        is_correct = student_answer_str == str(correct_idx)
        earned = q.points if is_correct else 0

        total_score += earned
        max_score += q.points

        db.add(
            QuizAnswer(
                attempt_id=attempt.id,
                question_id=q.id,
                student_answer=student_answer_str,
                is_correct=is_correct,
                earned_points=earned,
            )
        )
        graded_items.append(
            GradedAnswerResponse(
                question_id=q.id,
                question_text=q.question_text,
                student_answer=student_answer_str,
                correct_answer=correct_idx,
                correct_answer_text=correct_text,
                is_correct=is_correct,
                earned_points=earned,
                max_points=q.points,
                explanation=q.explanation,
            )
        )

    attempt.score = total_score
    attempt.max_score = max_score
    db.commit()

    percentage = round((total_score / max_score) * 100.0, 2) if max_score > 0 else 0.0
    return QuizAttemptResultResponse(
        attempt_id=attempt.id,
        quiz_id=quiz.id,
        quiz_title=quiz.title,
        course_id=course.id,
        course_title=course.title,
        user_id=current_user.id,
        user_name=current_user.full_name,
        score=total_score,
        max_score=max_score,
        percentage=percentage,
        completed_at=attempt.completed_at,
        answers=graded_items,
    )


def _serialize_attempt(attempt: QuizAttempt, quiz: Quiz, course: Course, user: User) -> QuizAttemptResultResponse:
    questions_by_id = {q.id: q for q in quiz.questions}
    answers_out: list[GradedAnswerResponse] = []
    for ans in attempt.answers:
        q = questions_by_id.get(ans.question_id)
        if q is None:
            continue
        options: list[str] = json.loads(q.options_json) if q.options_json else []
        correct_idx = int(q.correct_answer)
        correct_text = options[correct_idx] if 0 <= correct_idx < len(options) else q.correct_answer
        answers_out.append(
            GradedAnswerResponse(
                question_id=q.id,
                question_text=q.question_text,
                student_answer=ans.student_answer,
                correct_answer=correct_idx,
                correct_answer_text=correct_text,
                is_correct=ans.is_correct,
                earned_points=ans.earned_points,
                max_points=q.points,
                explanation=q.explanation,
                ai_feedback=ans.ai_feedback,
            )
        )
    percentage = round((attempt.score / attempt.max_score) * 100.0, 2) if attempt.max_score > 0 else 0.0
    return QuizAttemptResultResponse(
        attempt_id=attempt.id,
        quiz_id=quiz.id,
        quiz_title=quiz.title,
        course_id=course.id,
        course_title=course.title,
        user_id=user.id,
        user_name=user.full_name,
        score=attempt.score,
        max_score=attempt.max_score,
        percentage=percentage,
        completed_at=attempt.completed_at,
        answers=answers_out,
    )


def get_quiz_results(
    db: Session,
    quiz_id: int,
    current_user: User,
) -> list[QuizAttemptResultResponse]:
    quiz = _get_quiz_or_404(db, quiz_id)
    course = get_course_or_404(db, quiz.course_id)
    is_owner_or_admin = current_user.role == "admin" or course.instructor_id == current_user.id

    if current_user.role == "instructor" and not is_owner_or_admin:
        raise ForbiddenError("You do not have permission to view these quiz results.", "QUIZ_FORBIDDEN")

    stmt = (
        select(QuizAttempt, User)
        .join(User, QuizAttempt.user_id == User.id)
        .options(joinedload(QuizAttempt.answers))
        .where(QuizAttempt.quiz_id == quiz.id)
        .order_by(QuizAttempt.completed_at.desc(), QuizAttempt.id.desc())
    )
    if not is_owner_or_admin:
        stmt = stmt.where(QuizAttempt.user_id == current_user.id)

    rows = db.execute(stmt).unique().all()
    return [_serialize_attempt(attempt, quiz, course, user) for attempt, user in rows]


def get_my_attempts(db: Session, current_user: User) -> list[QuizAttemptResultResponse]:
    stmt = (
        select(QuizAttempt, Quiz, Course)
        .join(Quiz, QuizAttempt.quiz_id == Quiz.id)
        .join(Course, Quiz.course_id == Course.id)
        .options(joinedload(QuizAttempt.answers), joinedload(Quiz.questions))
        .where(QuizAttempt.user_id == current_user.id)
        .order_by(QuizAttempt.completed_at.desc(), QuizAttempt.id.desc())
    )
    rows = db.execute(stmt).unique().all()
    return [_serialize_attempt(attempt, quiz, course, current_user) for attempt, quiz, course in rows]
