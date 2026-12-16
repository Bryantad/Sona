"""Schema-1 task receipts with canonical hashes and redaction."""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .redaction import redact


def _hash(value: str) -> str:
    return "sha256:" + hashlib.sha256(value.encode("utf-8")).hexdigest()


def build_task_receipt(
    request, result, *, policy_hash: str, started_at: str | None = None,
    completed_at: str | None = None, duration_ms: int = 0,
) -> dict[str, Any]:
    timestamp = started_at or datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    finished = completed_at or timestamp
    context_payload = {
        "origin": request.context.origin,
        "target_files": list(request.target_files),
        "active_file": request.context.active_file,
        "selected_text_present": bool(request.context.selected_text),
        "selected_text_hash": _hash(request.context.selected_text or ""),
        "workspace_summary_hash": _hash(request.context.workspace_summary or ""),
    }
    patch_digest = None
    if result.patch_set:
        from .execution import patch_set_hash
        patch_digest = patch_set_hash(result.patch_set)
    payload = {
        "schema_version": 1, "task_id": request.task_id, "timestamp": timestamp,
        "started_at": timestamp, "completed_at": finished,
        "task_type": request.task_type.value, "provider": result.provider_id, "model": result.model_id,
        "local_execution": result.provider_id in {None, "deterministic", "ollama", "huggingface"},
        "prompt_hash": _hash(request.instruction),
        "response_hash": _hash(result.summary),
        "context_hash": _hash(json.dumps(context_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)),
        "context": {"origin": request.context.origin, "target_files": list(request.target_files), "selected_text_present": bool(request.context.selected_text)},
        "governance": list(result.governance_decisions), "approval": result.approval.to_dict() if result.approval else None,
        "files_proposed": [item.target_path for item in result.patch_set.files] if result.patch_set else [],
        "files_changed": [item.target_path for item in result.patch_set.files if item.applied] if result.patch_set else [],
        "post_write_hashes": {item.target_path: (None if item.operation == "delete" else item.proposed_hash) for item in result.patch_set.files if item.applied} if result.patch_set else {},
        "patch_hash": patch_digest,
        "verification": result.verification.to_dict() if result.verification else None,
        "duration_ms": int(duration_ms), "budget": result.budget.to_dict() if result.budget else None,
        "policy_hash": policy_hash, "status": result.status.value,
    }
    clean = redact(payload)
    clean["receipt_hash"] = _hash(json.dumps(clean, sort_keys=True, separators=(",", ":"), ensure_ascii=True))
    return clean


def write_receipt(
    receipt: dict[str, Any],
    path: str | Path,
    *,
    expected_parent_identity: tuple[int, ...] | None = None,
) -> Path:
    requested = Path(path)
    destination = requested.parent.resolve() / requested.name
    destination.parent.mkdir(parents=True, exist_ok=True)
    _verify_parent_identity(destination.parent, expected_parent_identity)
    text = json.dumps(receipt, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(text)
            temporary.flush()
            os.fsync(temporary.fileno())
        _verify_parent_identity(destination.parent, expected_parent_identity)
        temporary_path.replace(destination)
        temporary_path = None
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
    return destination


def _verify_parent_identity(
    directory: Path,
    expected_identity: tuple[int, ...] | None,
) -> None:
    if expected_identity is None:
        return
    current = directory.stat()
    identity = (current.st_dev, current.st_ino)
    if identity != expected_identity:
        raise OSError("Task receipt directory changed during write.")


def write_receipt_at(
    receipt: dict[str, Any],
    directory_fd: int,
    filename: str,
    *,
    expected_directory_path: Path,
    expected_directory_identity: tuple[int, ...],
) -> None:
    """Atomically write a receipt relative to an already-open directory handle."""
    if not filename or filename in {".", ".."} or "/" in filename or "\\" in filename:
        raise ValueError("receipt filename must be a single path component")
    _verify_parent_identity(expected_directory_path, expected_directory_identity)
    text = json.dumps(receipt, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    temporary_name = f".{filename}.{secrets.token_hex(12)}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(temporary_name, flags, 0o600, dir_fd=directory_fd)
    temporary_exists = True
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        _verify_parent_identity(expected_directory_path, expected_directory_identity)
        os.replace(
            temporary_name,
            filename,
            src_dir_fd=directory_fd,
            dst_dir_fd=directory_fd,
        )
        temporary_exists = False
        os.fsync(directory_fd)
    finally:
        if temporary_exists:
            os.unlink(temporary_name, dir_fd=directory_fd)
