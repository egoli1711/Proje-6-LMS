"""AI feature API routes with strict RBAC, lesson access checks, and rate limiting."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ai_service import AIService, get_ai_service
from backend.core.dependencies import enforce_ai_rate_limit, get_current_user, require_roles
from backend.core.exceptions import BadRequestError
from backend.schemas.ai import (
    AIUsageLogItem,
    AIUsageSummaryResponse,
    AnalyzeAnswerRequest,
    AnalyzeAnswerResponse,
    GenerateQuizRequest,
    GenerateQuizResponse,
    SummarizeRequest,
    SummarizeResponse,
    TutorRequest,
    TutorResponse,
)
from backend.services.course_service import ensure_course_owner_or_admin
from backend.services.lesson_service import ensure_lesson_read_access, get_lesson_or_404
from database import get_db
from models import AIUsageLog, User

router = APIRouter(prefix="/ai", tags=["AI"])


@router.post(
    "/summarize",
    response_model=SummarizeResponse,
    summary="Summarize lesson content using AI",
)
def summarize(
    payload: SummarizeRequest,
    current_user: User = Depends(enforce_ai_rate_limit),
    ai_svc: AIService = Depends(get_ai_service),
    db: Session = Depends(get_db),
) -> SummarizeResponse:
    title = (payload.title or "").strip() or "Ders İçeriği"
    content = (payload.content or "").strip()

    if payload.lesson_id is not None:
        lesson = get_lesson_or_404(db, payload.lesson_id)
        ensure_lesson_read_access(db, lesson, current_user)
        title = lesson.title
        content = lesson.content

    if not content:
        raise BadRequestError("Lesson content is required for summarization.", "CONTENT_REQUIRED")

    return ai_svc.summarize_lesson(
        db,
        user_id=current_user.id,
        title=title,
        content=content,
        length=payload.length,
        level=payload.level,
    )


@router.post(
    "/generate-quiz",
    response_model=GenerateQuizResponse,
    summary="Generate multiple-choice quiz questions with AI (instructor/admin)",
)
def generate_quiz(
    payload: GenerateQuizRequest,
    current_user: User = Depends(enforce_ai_rate_limit),
    _role_guard: User = Depends(require_roles("instructor", "admin")),
    ai_svc: AIService = Depends(get_ai_service),
    db: Session = Depends(get_db),
) -> GenerateQuizResponse:
    content = (payload.content or "").strip()
    if payload.lesson_id is not None:
        lesson = get_lesson_or_404(db, payload.lesson_id)
        ensure_course_owner_or_admin(lesson.course, current_user)
        content = lesson.content

    if not content:
        raise BadRequestError("Lesson content is required for quiz generation.", "CONTENT_REQUIRED")

    return ai_svc.generate_quiz(
        db,
        user_id=current_user.id,
        content=content,
        num_questions=payload.num_questions,
        difficulty=payload.difficulty,
        language=payload.language,
    )


@router.post(
    "/analyze-answer",
    response_model=AnalyzeAnswerResponse,
    summary="Analyze an open-ended student answer using AI",
)
def analyze_answer(
    payload: AnalyzeAnswerRequest,
    current_user: User = Depends(enforce_ai_rate_limit),
    ai_svc: AIService = Depends(get_ai_service),
    db: Session = Depends(get_db),
) -> AnalyzeAnswerResponse:
    return ai_svc.analyze_answer(
        db,
        user_id=current_user.id,
        question=payload.question,
        reference_answer=payload.reference_answer,
        student_answer=payload.student_answer,
        criteria=payload.criteria,
    )


@router.post(
    "/tutor",
    response_model=TutorResponse,
    summary="Ask the AI learning assistant a question",
)
def tutor(
    payload: TutorRequest,
    current_user: User = Depends(enforce_ai_rate_limit),
    ai_svc: AIService = Depends(get_ai_service),
    db: Session = Depends(get_db),
) -> TutorResponse:
    lesson_title: str | None = None
    lesson_content: str | None = None

    if payload.lesson_id is not None:
        lesson = get_lesson_or_404(db, payload.lesson_id)
        ensure_lesson_read_access(db, lesson, current_user)
        lesson_title = lesson.title
        lesson_content = lesson.content

    return ai_svc.tutor_chat(
        db,
        user_id=current_user.id,
        question=payload.question,
        lesson_id=payload.lesson_id,
        lesson_title=lesson_title,
        lesson_content=lesson_content,
        level=payload.level,
    )


@router.get(
    "/usage",
    response_model=AIUsageSummaryResponse,
    summary="View AI usage statistics (all for admin, own for others)",
)
def get_usage(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AIUsageSummaryResponse:
    filters = [] if current_user.role == "admin" else [AIUsageLog.user_id == current_user.id]

    totals = db.execute(
        select(
            func.count(AIUsageLog.id),
            func.coalesce(func.sum(AIUsageLog.input_tokens), 0),
            func.coalesce(func.sum(AIUsageLog.output_tokens), 0),
        ).where(*filters)
    ).one()
    total_requests = int(totals[0] or 0)
    total_input_tokens = int(totals[1] or 0)
    total_output_tokens = int(totals[2] or 0)

    status_counts = {
        str(st): int(cnt)
        for st, cnt in db.execute(
            select(AIUsageLog.status, func.count(AIUsageLog.id))
            .where(*filters)
            .group_by(AIUsageLog.status)
        ).all()
    }
    success_count = status_counts.get("success", 0)
    error_count = total_requests - success_count

    by_feature = {
        str(feat): int(cnt)
        for feat, cnt in db.execute(
            select(AIUsageLog.feature, func.count(AIUsageLog.id))
            .where(*filters)
            .group_by(AIUsageLog.feature)
        ).all()
    }
    by_provider = {
        str(prov): int(cnt)
        for prov, cnt in db.execute(
            select(AIUsageLog.provider, func.count(AIUsageLog.id))
            .where(*filters)
            .group_by(AIUsageLog.provider)
        ).all()
    }

    recent_logs = list(
        db.scalars(
            select(AIUsageLog)
            .where(*filters)
            .order_by(AIUsageLog.created_at.desc(), AIUsageLog.id.desc())
            .limit(50)
        ).all()
    )

    return AIUsageSummaryResponse(
        total_requests=total_requests,
        success_count=success_count,
        error_count=error_count,
        total_input_tokens=total_input_tokens,
        total_output_tokens=total_output_tokens,
        by_feature=by_feature,
        by_provider=by_provider,
        recent_logs=[AIUsageLogItem.model_validate(log) for log in recent_logs],
    )
