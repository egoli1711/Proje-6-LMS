"""Cloud runtime helper for Streamlit Community Cloud single-repo deployments.

Synchronizes `st.secrets` into environment variables, boots/reloads the FastAPI
backend on loopback when secrets change, and ensures demo accounts are seeded
across Streamlit Cloud hot-reloads. Zero database/ORM imports here.
"""

from __future__ import annotations

import atexit
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any
from urllib.parse import urlparse

from frontend.services.api_client import APIClient, APIClientError, normalize_backend_url

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SEED_REVISION = "v2-2380"
_BACKEND_PROCESS: subprocess.Popen[bytes] | None = None
_BACKEND_SECRETS_FINGERPRINT: str | None = None


def is_local_backend_url(url: str) -> bool:
    """Return True only when the URL targets loopback (localhost / 127.0.0.1)."""
    parsed = urlparse(normalize_backend_url(url))
    return (parsed.hostname or "").lower() in ("127.0.0.1", "localhost")


def _extract_port(url: str, default: int = 8000) -> int:
    parsed = urlparse(normalize_backend_url(url))
    if parsed.port:
        return parsed.port
    return 443 if parsed.scheme == "https" else default


def _subprocess_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = os.environ.copy()
    existing_pp = env.get("PYTHONPATH", "").strip()
    root_str = str(PROJECT_ROOT)
    env["PYTHONPATH"] = f"{root_str}{os.pathsep}{existing_pp}" if existing_pp else root_str
    if extra:
        env.update(extra)
    return env


def get_secrets_fingerprint() -> str:
    """Compute a non-reversible digest of relevant backend/AI environment settings."""
    tracked_keys = (
        "GEMINI_API_KEY",
        "GROQ_API_KEY",
        "AI_PROVIDER",
        "AI_MODEL",
        "GEMINI_MODEL",
        "GROQ_MODEL",
        "DATABASE_URL",
        "JWT_SECRET_KEY",
        "SEED_ADMIN_PASSWORD",
        "SEED_INSTRUCTOR_PASSWORD",
        "SEED_STUDENT_PASSWORD",
    )
    snapshot = {k: os.environ.get(k, "") for k in tracked_keys}
    raw = json.dumps(snapshot, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def sync_streamlit_secrets(secrets_mapping: Any | None = None) -> int:
    """Copy top-level scalar keys from Streamlit secrets into `os.environ`.

    Streamlit Secrets are treated as authoritative so updating keys in the Cloud
    dashboard immediately overrides stale or empty environment values.
    Returns the number of environment variables written.
    """
    if secrets_mapping is None:
        try:
            import streamlit as st

            secrets_mapping = st.secrets
        except Exception:
            return 0

    updated = 0
    try:
        items = list(secrets_mapping.items())
    except Exception:
        return 0

    for key, value in items:
        if isinstance(value, (str, int, float, bool)):
            env_key = str(key).strip()
            env_val = str(value).strip()
            if not env_key or not env_val:
                continue
            existing_val = os.environ.get(env_key, "").strip()
            if env_val.startswith("replace_with_") and existing_val:
                continue
            if existing_val != env_val:
                os.environ[env_key] = env_val
                updated += 1
    return updated


def _cleanup_backend() -> None:
    global _BACKEND_PROCESS, _BACKEND_SECRETS_FINGERPRINT
    if _BACKEND_PROCESS is not None and _BACKEND_PROCESS.poll() is None:
        try:
            _BACKEND_PROCESS.terminate()
            _BACKEND_PROCESS.wait(timeout=3)
        except Exception:
            try:
                _BACKEND_PROCESS.kill()
            except Exception:
                pass
    _BACKEND_PROCESS = None
    _BACKEND_SECRETS_FINGERPRINT = None


def _start_embedded_uvicorn(port: int, fingerprint: str) -> subprocess.Popen[bytes]:
    global _BACKEND_PROCESS, _BACKEND_SECRETS_FINGERPRINT
    if (
        _BACKEND_PROCESS is not None
        and _BACKEND_PROCESS.poll() is None
        and _BACKEND_SECRETS_FINGERPRINT == fingerprint
    ):
        return _BACKEND_PROCESS

    if _BACKEND_PROCESS is not None and _BACKEND_PROCESS.poll() is None:
        _cleanup_backend()
        time.sleep(0.25)

    env = _subprocess_env({"BACKEND_URL": f"http://127.0.0.1:{port}"})
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
            "--log-level",
            "warning",
        ],
        cwd=str(PROJECT_ROOT),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    _BACKEND_PROCESS = proc
    _BACKEND_SECRETS_FINGERPRINT = fingerprint
    atexit.register(_cleanup_backend)
    return proc


def _maybe_run_auto_seed() -> bool:
    flag = os.getenv("AUTO_SEED_DEMO", "true").strip().lower()
    if flag in ("0", "false", "no"):
        return True
    try:
        result = subprocess.run(
            [sys.executable, "-m", "scripts.seed_data"],
            cwd=str(PROJECT_ROOT),
            env=_subprocess_env(),
            check=False,
            timeout=25,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return result.returncode == 0
    except Exception:
        return False


def ensure_backend_running() -> dict[str, Any]:
    """Ensure backend API is reachable, secrets are current, and demo seed is synced."""
    import streamlit as st

    sync_streamlit_secrets()
    backend_url = normalize_backend_url(os.getenv("BACKEND_URL", "http://127.0.0.1:8000"))
    is_local = is_local_backend_url(backend_url)
    fingerprint = get_secrets_fingerprint()

    @st.cache_resource(show_spinner=False)
    def _ensure_seeded_once(_revision: str, _fp: str) -> bool:
        return _maybe_run_auto_seed()

    @st.cache_resource(show_spinner="Sunucu servisi başlatılıyor...")
    def _boot_for_secrets(target_port: int, fp: str) -> bool:
        _start_embedded_uvicorn(target_port, fp)
        probe = APIClient(base_url=f"http://127.0.0.1:{target_port}")
        deadline = time.monotonic() + 18.0
        while time.monotonic() < deadline:
            try:
                if probe.check_health().get("status") == "ok":
                    return True
            except APIClientError:
                time.sleep(0.35)
        return False

    # If we own the embedded backend and Secrets changed, restart it cleanly with new env
    if (
        is_local
        and _BACKEND_PROCESS is not None
        and _BACKEND_PROCESS.poll() is None
        and _BACKEND_SECRETS_FINGERPRINT != fingerprint
    ):
        port = _extract_port(backend_url, default=8000)
        ready = _boot_for_secrets(port, fingerprint)
        if ready:
            _ensure_seeded_once(SEED_REVISION, fingerprint)
        return {"ready": ready, "mode": "embedded_reloaded", "url": backend_url}

    client = APIClient(base_url=backend_url)
    try:
        health = client.check_health()
        ok = health.get("status") == "ok"
        if ok and is_local:
            _ensure_seeded_once(SEED_REVISION, fingerprint)
        return {"ready": ok, "mode": "external", "url": backend_url}
    except APIClientError:
        pass

    if not is_local:
        return {"ready": False, "mode": "remote_unreachable", "url": backend_url}

    port = _extract_port(backend_url, default=8000)
    ready = _boot_for_secrets(port, fingerprint)
    if ready:
        _ensure_seeded_once(SEED_REVISION, fingerprint)
    return {"ready": ready, "mode": "embedded", "url": backend_url}
