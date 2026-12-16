"""
Ollama local model helpers.

Centralized checks for Ollama availability and model presence.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import urllib.request
from typing import Any
from urllib.parse import urlsplit

from sona.stdlib._process_capture import capture_bounded_output
from sona._process_tree import popen_managed_process_tree

DEFAULT_OLLAMA_MODEL = "qwen2.5-coder:7b"
DEFAULT_OLLAMA_HOST = "http://localhost:11434"
MAX_OLLAMA_METADATA_BYTES = 2_000_000
_OLLAMA_URL_PATTERN = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
_OLLAMA_SENSITIVE_ERROR_PATTERN = re.compile(
    r"(?ix)"
    r"\b(?:api[_-]?(?:key|token)|access[_-]?token|auth[_-]?token|token|password|secret|credential|private[_-]?key)\b\s*[:=]\s*\S+"
    r"|\b[A-Z]:[\\/][^\s<>\"']+"
    r"|\\\\[^/\\\s]+[\\/][^\s<>\"']+"
    r"|(?<!:)//[^/\\\s]+[/\\][^\s<>\"']+"
    r"|(?<![:\w])/(?:Users|home|root|private|tmp|var|etc|opt|mnt|workspace|run|srv)(?:/|$)[^\s<>\"']*"
)
_SAFE_OLLAMA_ERROR = "Ollama operation failed safely."


def normalize_ollama_host(host: str | None = None) -> str:
    """Normalize the Ollama host URL."""
    host = host or os.getenv("OLLAMA_HOST") or DEFAULT_OLLAMA_HOST
    host = host.strip()
    if not host:
        return DEFAULT_OLLAMA_HOST
    if not host.startswith(("http://", "https://")):
        host = f"http://{host}"
    return host.rstrip("/")


def sanitize_ollama_host(host: str | None) -> str:
    """Return an origin-only Ollama endpoint safe for user-visible output."""
    value = str(host or "").strip()
    if not value:
        return "unknown"
    try:
        parsed = urlsplit(normalize_ollama_host(value))
        hostname = parsed.hostname
        if parsed.scheme.lower() not in {"http", "https"} or not hostname:
            return "<invalid Ollama endpoint>"
        port = parsed.port
    except ValueError:
        return "<invalid Ollama endpoint>"

    safe_hostname = f"[{hostname}]" if ":" in hostname else hostname
    authority = safe_hostname if port is None else f"{safe_hostname}:{port}"
    return f"{parsed.scheme.lower()}://{authority}"


def sanitize_ollama_error(error: object) -> str:
    """Redact endpoint, path, and credential details from provider errors."""
    text = str(error)

    def redact_url(match: re.Match[str]) -> str:
        value = match.group(0)
        suffix = ""
        while value and value[-1] in ".,;:!?)]}":
            suffix = value[-1] + suffix
            value = value[:-1]
        return sanitize_ollama_host(value) + suffix

    text = _OLLAMA_URL_PATTERN.sub(redact_url, text)
    if _OLLAMA_SENSITIVE_ERROR_PATTERN.search(text):
        return _SAFE_OLLAMA_ERROR
    return text


def sanitize_ollama_status(status: dict[str, Any]) -> dict[str, Any]:
    """Copy status data while redacting credentials from display fields."""
    sanitized = dict(status)
    if "ollama_host" in sanitized:
        sanitized["ollama_host"] = sanitize_ollama_host(sanitized["ollama_host"])
    if sanitized.get("error") is not None:
        sanitized["error"] = sanitize_ollama_error(sanitized["error"])
    return sanitized


def request_ollama_json(
    host: str,
    path: str,
    payload: dict[str, Any] | None = None,
    *,
    timeout: float = 3.0,
) -> dict[str, Any]:
    """Send a request to Ollama and parse the JSON response."""
    url = f"{host}{path}"
    data = None
    headers = {}
    method = "GET"
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
        method = "POST"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        body = response.read(MAX_OLLAMA_METADATA_BYTES + 1)
    if len(body) > MAX_OLLAMA_METADATA_BYTES:
        raise ValueError("Ollama response exceeded the configured byte limit")
    if not body:
        return {}
    return json.loads(body.decode("utf-8"))


def _format_error(exc: Exception) -> str:
    return sanitize_ollama_error(str(exc) or exc.__class__.__name__)


def _model_installed(model: str, available: list[str]) -> bool:
    if not model:
        return False
    if model in available:
        return True
    if ":" not in model and f"{model}:latest" in available:
        return True
    return False


def _pull_model(model: str) -> dict[str, Any]:
    result = {"pulled": False}
    try:
        proc, job = popen_managed_process_tree(
            ["ollama", "pull", model],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            kill_on_close=False,
        )
    except FileNotFoundError as exc:
        result["error"] = _format_error(exc)
        return result

    try:
        captured = capture_bounded_output(proc, timeout=None, process_job=job)
    finally:
        if job is not None:
            job.close()
    if captured.output_exceeded:
        result["error"] = captured.stderr
        return result

    if captured.returncode == 0:
        result["pulled"] = True
        return result

    stderr = captured.stderr.strip()
    stdout = captured.stdout.strip()
    result["error"] = stderr or stdout or "ollama pull failed"
    return result


def ensure_local_model(
    model: str | None = None,
    *,
    pull_if_missing: bool = False,
    quiet: bool = False,
    host: str | None = None,
    timeout: float = 0.75,
) -> dict[str, Any]:
    """Check whether Ollama is running and the model is installed."""
    model = model or os.getenv("SONA_OLLAMA_MODEL") or DEFAULT_OLLAMA_MODEL
    host = normalize_ollama_host(host)

    status: dict[str, Any] = {
        "status": "unknown",
        "model": model,
        "ollama_host": host,
        "ollama_running": False,
        "installed": False,
        "pulled": False,
        "models": [],
    }

    try:
        version = request_ollama_json(host, "/api/version", timeout=timeout)
    except Exception as exc:
        status["status"] = "not_running"
        status["error"] = _format_error(exc)
        return status

    status["ollama_running"] = True
    if isinstance(version, dict):
        status["version"] = version.get("version")

    try:
        tags = request_ollama_json(host, "/api/tags", timeout=timeout)
    except Exception as exc:
        status["status"] = "error"
        status["error"] = _format_error(exc)
        return status

    models: list[str] = []
    if isinstance(tags, dict):
        for entry in tags.get("models", []) or []:
            if isinstance(entry, dict):
                name = entry.get("name")
                if name:
                    models.append(name)
    status["models"] = models

    installed = _model_installed(model, models)
    status["installed"] = installed
    if installed:
        status["status"] = "ready"
        return status

    status["status"] = "missing"
    if not pull_if_missing:
        return status

    pull_result = _pull_model(model)
    status.update(pull_result)

    if pull_result.get("pulled"):
        try:
            tags = request_ollama_json(host, "/api/tags", timeout=timeout)
        except Exception as exc:
            status["status"] = "error"
            status["error"] = _format_error(exc)
            return status

        models = []
        if isinstance(tags, dict):
            for entry in tags.get("models", []) or []:
                if isinstance(entry, dict):
                    name = entry.get("name")
                    if name:
                        models.append(name)
        status["models"] = models

        installed = _model_installed(model, models)
        status["installed"] = installed
        status["status"] = "ready" if installed else "missing"
        return status

    if pull_result.get("error") and not quiet:
        status["error"] = pull_result["error"]
    return status
