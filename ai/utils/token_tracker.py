"""AI token estimation and database usage logging (metadata only)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from models import AIUsageLog


def estimate_tokens(text: str) -> int:
    """Rough fallback token estimator (~4 chars per token)."""
    cleaned = (text or "").strip()
    if not cleaned:
        return 0
    return max(1, len(cleaned) // 4)


def record_ai_usage(
    db: Session,
    *,
    user_id: int,
    feature: str,
    provider: str,
    model_name: str,
    input_tokens: int,
    output_tokens: int,
    status: str,
) -> AIUsageLog:
    """Persist AI usage metadata without storing sensitive prompt/answer content."""
    log = AIUsageLog(
        user_id=user_id,
        feature=feature,
        provider=provider,
        model_name=model_name,
        input_tokens=max(0, int(input_tokens)),
        output_tokens=max(0, int(output_tokens)),
        status=status,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log
