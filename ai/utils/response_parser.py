"""Safe JSON extraction and Pydantic validation for LLM responses."""

from __future__ import annotations

import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from backend.core.exceptions import AIServiceError

ModelT = TypeVar("ModelT", bound=BaseModel)

_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)


def extract_json_payload(raw_text: str) -> dict | list:
    """Extract and parse a JSON object or array from raw LLM text."""
    text = (raw_text or "").strip()
    if not text:
        raise AIServiceError("AI returned an empty response.", status_code=502, error_code="AI_INVALID_JSON")

    fenced = _CODE_FENCE_RE.search(text)
    if fenced:
        text = fenced.group(1).strip()

    try:
        parsed = json.loads(text)
        if isinstance(parsed, (dict, list)):
            return parsed
    except json.JSONDecodeError:
        pass

    # Fallback: attempt to slice from first '{' to last '}'
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        try:
            parsed = json.loads(text[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    raise AIServiceError(
        "AI returned an invalid JSON format.",
        status_code=502,
        error_code="AI_INVALID_JSON",
    )


def parse_and_validate(raw_text: str, schema: type[ModelT]) -> ModelT:
    """Parse LLM JSON text and validate strictly against a Pydantic schema."""
    payload = extract_json_payload(raw_text)
    try:
        return schema.model_validate(payload)
    except ValidationError as exc:
        raise AIServiceError(
            "AI response did not match the expected structured format.",
            status_code=502,
            error_code="AI_SCHEMA_VALIDATION_FAILED",
        ) from exc
