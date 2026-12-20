"""HTTP client with connection pooling, IPv4 localhost normalization, and TTL caching.

IMPORTANT: Streamlit frontend must NEVER import database, models, or sqlalchemy.
"""

from __future__ import annotations

import hashlib
import os
from threading import Lock
from time import perf_counter
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()

_CLIENT_LOCK = Lock()
_SHARED_CLIENT: httpx.Client | None = None
_SHARED_TIMEOUT = 35.0
_DEFAULT_LIMITS = httpx.Limits(
    max_connections=20,
    max_keepalive_connections=10,
    keepalive_expiry=30.0,
)


def normalize_backend_url(raw_url: str) -> str:
    """Normalize local 'localhost' URLs to '127.0.0.1' to avoid Windows IPv6 ~2s stalls."""
    cleaned = (raw_url or "http://127.0.0.1:8000").strip().rstrip("/")
    if cleaned.startswith("http://localhost:") or cleaned == "http://localhost":
        return cleaned.replace("http://localhost", "http://127.0.0.1", 1)
    if cleaned.startswith("https://localhost:") or cleaned == "https://localhost":
        return cleaned.replace("https://localhost", "https://127.0.0.1", 1)
    return cleaned


def _get_shared_client() -> httpx.Client:
    """Return a lazily initialized thread-safe pooled httpx.Client."""
    global _SHARED_CLIENT
    if _SHARED_CLIENT is None or _SHARED_CLIENT.is_closed:
        with _CLIENT_LOCK:
            if _SHARED_CLIENT is None or _SHARED_CLIENT.is_closed:
                _SHARED_CLIENT = httpx.Client(
                    timeout=_SHARED_TIMEOUT,
                    limits=_DEFAULT_LIMITS,
                    follow_redirects=False,
                )
    return _SHARED_CLIENT


def token_cache_key(token: str | None) -> str:
    """Derive a non-reversible cache key digest from an access token."""
    if not token:
        return "anon"
    return hashlib.sha256(token.encode("utf-8")).hexdigest()[:16]


class APIClientError(Exception):
    """User-friendly error raised when a backend API call fails."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class APIClient:
    """Complete REST client covering all AI-Powered LMS backend endpoints."""

    def __init__(
        self,
        base_url: str | None = None,
        token: str | None = None,
        timeout: float = 35.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        raw_url = base_url or os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
        self.base_url = normalize_backend_url(raw_url)
        self.api_prefix = "/api/v1"
        self.token = token
        self.timeout = timeout
        self.transport = transport
        self.last_latency_ms: float | None = None

    def _headers(self) -> dict[str, str]:
        headers: dict[str, str] = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_data: dict[str, Any] | None = None,
        form_data: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> Any:
        url = f"{self.base_url}{self.api_prefix}{path}"
        clean_params = {k: v for k, v in (params or {}).items() if v is not None and v != ""}
        req_timeout = timeout or self.timeout
        started = perf_counter()

        try:
            if self.transport is not None:
                with httpx.Client(timeout=req_timeout, transport=self.transport) as client:
                    response = client.request(
                        method=method,
                        url=url,
                        params=clean_params or None,
                        json=json_data,
                        data=form_data,
                        headers=self._headers(),
                    )
            else:
                client = _get_shared_client()
                response = client.request(
                    method=method,
                    url=url,
                    params=clean_params or None,
                    json=json_data,
                    data=form_data,
                    headers=self._headers(),
                    timeout=req_timeout,
                )
        except httpx.TimeoutException as exc:
            raise APIClientError("Sunucu yanıt vermedi (zaman aşımı). Lütfen tekrar deneyin.") from exc
        except httpx.RequestError as exc:
            raise APIClientError(
                "Backend API sunucusuna bağlanılamadı. FastAPI servisinin çalıştığından emin olun."
            ) from exc
        finally:
            self.last_latency_ms = round((perf_counter() - started) * 1000.0, 1)

        if response.status_code >= 400:
            detail = "İstek işlenirken bir hata oluştu."
            try:
                body = response.json()
                if isinstance(body, dict) and body.get("detail"):
                    raw_detail = body["detail"]
                    detail = raw_detail if isinstance(raw_detail, str) else str(raw_detail)
            except ValueError:
                pass
            raise APIClientError(detail, status_code=response.status_code)

        if response.status_code == 204 or not response.content:
            return None
        return response.json()

    # Health
    def check_health(self) -> dict[str, Any]:
        return self._request("GET", "/health", timeout=4.0)

    # Auth
    def register(self, full_name: str, email: str, password: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/auth/register",
            json_data={"full_name": full_name, "email": email, "password": password},
        )

    def login(self, email: str, password: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/auth/login",
            form_data={"username": email, "password": password},
        )

    def get_me(self) -> dict[str, Any]:
        return self._request("GET", "/auth/me")

    def logout(self) -> dict[str, Any]:
        return self._request("POST", "/auth/logout")

    # Users
    def get_my_profile(self) -> dict[str, Any]:
        return self._request("GET", "/users/me")

    def update_my_profile(self, full_name: str) -> dict[str, Any]:
        return self._request("PATCH", "/users/me", json_data={"full_name": full_name})

    def list_users(self, role: str | None = None, search: str | None = None) -> list[dict[str, Any]]:
        return self._request("GET", "/users", params={"role": role, "search": search})

    def update_user_admin(
        self,
        user_id: int,
        role: str | None = None,
        is_active: bool | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        if role is not None:
            payload["role"] = role
        if is_active is not None:
            payload["is_active"] = is_active
        return self._request("PATCH", f"/users/{user_id}", json_data=payload)

    # Courses
    def list_courses(
        self,
        category: str | None = None,
        level: str | None = None,
        search: str | None = None,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        return self._request(
            "GET",
            "/courses",
            params={"category": category, "level": level, "search": search, "status": status},
        )

    def get_my_courses(self) -> list[dict[str, Any]]:
        return self._request("GET", "/courses/my")

    def get_course(self, course_id: int) -> dict[str, Any]:
        return self._request("GET", f"/courses/{course_id}")

    def create_course(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/courses", json_data=payload)

    def update_course(self, course_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/courses/{course_id}", json_data=payload)

    def archive_course(self, course_id: int) -> dict[str, Any]:
        return self._request("DELETE", f"/courses/{course_id}")

    # Lessons
    def list_course_lessons(self, course_id: int) -> list[dict[str, Any]]:
        return self._request("GET", f"/courses/{course_id}/lessons")

    def get_lesson(self, lesson_id: int) -> dict[str, Any]:
        return self._request("GET", f"/lessons/{lesson_id}")

    def create_lesson(self, course_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/courses/{course_id}/lessons", json_data=payload)

    def update_lesson(self, lesson_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/lessons/{lesson_id}", json_data=payload)

    def delete_lesson(self, lesson_id: int) -> None:
        self._request("DELETE", f"/lessons/{lesson_id}")

    # Enrollments
    def enroll(self, course_id: int) -> dict[str, Any]:
        return self._request("POST", "/enrollments", json_data={"course_id": course_id})

    def get_my_enrollments(self) -> list[dict[str, Any]]:
        return self._request("GET", "/enrollments/me")

    def get_course_enrollments(self, course_id: int) -> list[dict[str, Any]]:
        return self._request("GET", f"/enrollments/course/{course_id}")

    # Progress
    def complete_lesson(self, lesson_id: int) -> dict[str, Any]:
        return self._request("POST", f"/progress/lessons/{lesson_id}/complete")

    def get_course_progress(self, course_id: int) -> dict[str, Any]:
        return self._request("GET", f"/progress/courses/{course_id}")

    def get_my_progress(self) -> dict[str, Any]:
        return self._request("GET", "/progress/me")

    # Quizzes
    def list_course_quizzes(self, course_id: int) -> list[dict[str, Any]]:
        return self._request("GET", f"/courses/{course_id}/quizzes")

    def get_quiz(self, quiz_id: int) -> dict[str, Any]:
        return self._request("GET", f"/quizzes/{quiz_id}")

    def create_quiz(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/quizzes", json_data=payload)

    def submit_quiz(self, quiz_id: int, answers: dict[str, int]) -> dict[str, Any]:
        return self._request("POST", f"/quizzes/{quiz_id}/submit", json_data={"answers": answers})

    def get_quiz_results(self, quiz_id: int) -> list[dict[str, Any]]:
        return self._request("GET", f"/quizzes/{quiz_id}/results")

    def get_my_quiz_attempts(self) -> list[dict[str, Any]]:
        return self._request("GET", "/quizzes/my-attempts")

    # AI
    def ai_summarize(
        self,
        *,
        lesson_id: int | None = None,
        title: str | None = None,
        content: str | None = None,
        length: str = "medium",
        level: str = "beginner",
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"length": length, "level": level}
        if lesson_id is not None:
            payload["lesson_id"] = lesson_id
        if title:
            payload["title"] = title
        if content:
            payload["content"] = content
        return self._request("POST", "/ai/summarize", json_data=payload, timeout=60.0)

    def ai_generate_quiz(
        self,
        *,
        lesson_id: int | None = None,
        content: str | None = None,
        num_questions: int = 5,
        difficulty: str = "medium",
        language: str = "Turkish",
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "num_questions": num_questions,
            "difficulty": difficulty,
            "language": language,
        }
        if lesson_id is not None:
            payload["lesson_id"] = lesson_id
        if content:
            payload["content"] = content
        return self._request("POST", "/ai/generate-quiz", json_data=payload, timeout=60.0)

    def ai_analyze_answer(
        self,
        *,
        question: str,
        reference_answer: str,
        student_answer: str,
        criteria: str = "",
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/ai/analyze-answer",
            json_data={
                "question": question,
                "reference_answer": reference_answer,
                "student_answer": student_answer,
                "criteria": criteria,
            },
            timeout=60.0,
        )

    def ai_tutor(
        self,
        *,
        question: str,
        lesson_id: int | None = None,
        level: str = "beginner",
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"question": question, "level": level}
        if lesson_id is not None:
            payload["lesson_id"] = lesson_id
        return self._request("POST", "/ai/tutor", json_data=payload, timeout=60.0)

    def get_ai_usage(self) -> dict[str, Any]:
        return self._request("GET", "/ai/usage")

    # Analytics
    def get_admin_analytics(self) -> dict[str, Any]:
        return self._request("GET", "/analytics/admin")

    def get_instructor_analytics(self) -> dict[str, Any]:
        return self._request("GET", "/analytics/instructor")

    def get_student_analytics(self) -> dict[str, Any]:
        return self._request("GET", "/analytics/student")


def get_session_client() -> APIClient:
    """Build an APIClient authenticated with the current Streamlit session token."""
    import streamlit as st

    return APIClient(token=st.session_state.get("access_token"))


def clear_api_cache() -> None:
    """Invalidate all short-TTL Streamlit API caches after mutations."""
    import streamlit as st

    st.cache_data.clear()


def _cached_call(ttl: int):
    """Helper decorator factory wrapping Streamlit cache_data safely."""
    import streamlit as st

    return st.cache_data(ttl=ttl, show_spinner=False)


def cached_health() -> tuple[dict[str, Any], float]:
    """Fetch backend health status and latency with a 30s TTL cache."""
    import streamlit as st

    @st.cache_data(ttl=30, show_spinner=False)
    def _fetch() -> tuple[dict[str, Any], float]:
        client = APIClient()
        data = client.check_health()
        return data, float(client.last_latency_ms or 0.0)

    return _fetch()


def cached_list_courses(
    category: str | None = None,
    level: str | None = None,
    search: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    import streamlit as st

    token = st.session_state.get("access_token")
    tk = token_cache_key(token)

    @st.cache_data(ttl=25, show_spinner=False)
    def _fetch(_tk: str, cat: str | None, lvl: str | None, srch: str | None, st_filter: str | None):
        return APIClient(token=token).list_courses(
            category=cat, level=lvl, search=srch, status=st_filter
        )

    return _fetch(tk, category, level, search, status)


def cached_my_courses() -> list[dict[str, Any]]:
    import streamlit as st

    token = st.session_state.get("access_token")
    tk = token_cache_key(token)

    @st.cache_data(ttl=25, show_spinner=False)
    def _fetch(_tk: str):
        return APIClient(token=token).get_my_courses()

    return _fetch(tk)


def cached_my_enrollments() -> list[dict[str, Any]]:
    import streamlit as st

    token = st.session_state.get("access_token")
    tk = token_cache_key(token)

    @st.cache_data(ttl=20, show_spinner=False)
    def _fetch(_tk: str):
        return APIClient(token=token).get_my_enrollments()

    return _fetch(tk)


def cached_course_lessons(course_id: int) -> list[dict[str, Any]]:
    import streamlit as st

    token = st.session_state.get("access_token")
    tk = token_cache_key(token)

    @st.cache_data(ttl=30, show_spinner=False)
    def _fetch(_tk: str, cid: int):
        return APIClient(token=token).list_course_lessons(cid)

    return _fetch(tk, course_id)


def cached_course_progress(course_id: int) -> dict[str, Any]:
    import streamlit as st

    token = st.session_state.get("access_token")
    tk = token_cache_key(token)

    @st.cache_data(ttl=20, show_spinner=False)
    def _fetch(_tk: str, cid: int):
        return APIClient(token=token).get_course_progress(cid)

    return _fetch(tk, course_id)


def cached_student_analytics() -> dict[str, Any]:
    import streamlit as st

    token = st.session_state.get("access_token")
    tk = token_cache_key(token)

    @st.cache_data(ttl=20, show_spinner=False)
    def _fetch(_tk: str):
        return APIClient(token=token).get_student_analytics()

    return _fetch(tk)


def cached_instructor_analytics() -> dict[str, Any]:
    import streamlit as st

    token = st.session_state.get("access_token")
    tk = token_cache_key(token)

    @st.cache_data(ttl=20, show_spinner=False)
    def _fetch(_tk: str):
        return APIClient(token=token).get_instructor_analytics()

    return _fetch(tk)


def cached_admin_analytics() -> dict[str, Any]:
    import streamlit as st

    token = st.session_state.get("access_token")
    tk = token_cache_key(token)

    @st.cache_data(ttl=20, show_spinner=False)
    def _fetch(_tk: str):
        return APIClient(token=token).get_admin_analytics()

    return _fetch(tk)


def cached_my_quiz_attempts() -> list[dict[str, Any]]:
    import streamlit as st

    token = st.session_state.get("access_token")
    tk = token_cache_key(token)

    @st.cache_data(ttl=20, show_spinner=False)
    def _fetch(_tk: str):
        return APIClient(token=token).get_my_quiz_attempts()

    return _fetch(tk)


def cached_ai_usage() -> dict[str, Any]:
    import streamlit as st

    token = st.session_state.get("access_token")
    tk = token_cache_key(token)

    @st.cache_data(ttl=20, show_spinner=False)
    def _fetch(_tk: str):
        return APIClient(token=token).get_ai_usage()

    return _fetch(tk)


def cached_list_users() -> list[dict[str, Any]]:
    import streamlit as st

    token = st.session_state.get("access_token")
    tk = token_cache_key(token)

    @st.cache_data(ttl=20, show_spinner=False)
    def _fetch(_tk: str):
        return APIClient(token=token).list_users()

    return _fetch(tk)


def cached_my_profile() -> dict[str, Any]:
    import streamlit as st

    token = st.session_state.get("access_token")
    tk = token_cache_key(token)

    @st.cache_data(ttl=30, show_spinner=False)
    def _fetch(_tk: str):
        return APIClient(token=token).get_my_profile()

    return _fetch(tk)


def clear_auth_session() -> None:
    """Remove all authentication keys and cached API data from Streamlit."""
    import streamlit as st

    for key in (
        "access_token",
        "user",
        "ai_chat_history",
        "selected_course_id",
        "active_lesson_id",
        "ai_context_lesson_id",
        "ai_context_lesson_title",
        "generated_quiz_draft",
        "last_quiz_result",
    ):
        st.session_state.pop(key, None)
    clear_api_cache()


def handle_api_error(exc: APIClientError) -> None:
    """Render a friendly error message and clear session on 401."""
    import streamlit as st

    if exc.status_code == 401:
        clear_auth_session()
        st.warning("Oturumunuzun süresi doldu. Lütfen tekrar giriş yapın.")
        st.rerun()
    st.error(exc.message)
