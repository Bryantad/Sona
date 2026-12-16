"""Private supervised transport for the explicitly selected Native installation."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import subprocess
import threading
import time
from pathlib import Path

from . import __version__
from ._local_path import local_path as _local_path
from ._process_tree import _terminate_process_tree, popen_managed_process_tree

_LIMITS = {
    "source_bytes": 8192,
    "tokens": 512,
    "nesting": 8,
    "expression_steps": 64,
    "worlds": 3,
    "files": 16,
    "file_bytes": 65536,
    "string_bytes": 65536,
    "stdout_bytes": 16384,
    "events": 256,
    "instructions": 10000,
    "elapsed_ms": 5000,
    "transport_bytes": 262144,
}
_ENVELOPE = {"schema_id": "sona.multiverse.schema-1", "schema_version": 1, "origin": "simulated"}
_REASONS = (
    "runner_unavailable",
    "invalid_source",
    "invalid_scenario",
    "unsupported",
    "limit_exceeded",
    "cancelled",
    "internal_error",
)


def _error(reason: str) -> dict:
    return {
        **_ENVELOPE,
        "status": "error",
        "comparisons": None,
        "diagnostic": {
            "diagnostic_id": f"MULTIVERSE-{_REASONS.index(reason) + 1:03d}",
            "reason": reason,
        },
    }


class _Stopped(Exception):
    pass


def _check(deadline: float, cancelled: threading.Event | None) -> None:
    if cancelled is not None and cancelled.is_set():
        raise _Stopped("cancelled")
    if time.monotonic() >= deadline:
        raise _Stopped("limit_exceeded")


def _exchange(
    command: list[str],
    payload: bytes,
    deadline: float,
    cancelled: threading.Event | None,
    limit: int,
    greeting: bytes = b"",
) -> tuple[int, bytes]:
    """One process tree per exchange; include stdin backpressure and pipe EOF in the deadline."""
    _check(deadline, cancelled)
    process, job = popen_managed_process_tree(
        command,
        shell=False,
        kill_on_close=True,
        bufsize=0,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=str(Path(command[0]).parent),
        env={k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ},
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    assert process.stdin and process.stdout and process.stderr
    output = bytearray()
    lock = threading.Lock()
    remaining = limit - len(greeting)
    failed = threading.Event()
    overflow = threading.Event()
    noisy = threading.Event()
    ready = threading.Event()
    if not greeting:
        ready.set()

    def drain(stream, stderr: bool) -> None:
        nonlocal remaining
        try:
            with stream:
                if greeting and not stderr:
                    if stream.readline(len(greeting) + 1) != greeting:
                        failed.set()
                        return
                    ready.set()
                while chunk := stream.read(8192):
                    with lock:
                        if len(chunk) > remaining:
                            overflow.set()
                            return
                        remaining -= len(chunk)
                        if stderr:
                            noisy.set()
                        else:
                            output.extend(chunk)
        except (OSError, ValueError):
            failed.set()

    def send() -> None:
        try:
            with process.stdin as stream:
                while not ready.wait(0.01):
                    if failed.is_set() or overflow.is_set():
                        return
                pending = memoryview(payload)
                while pending:
                    if failed.is_set() or overflow.is_set() or noisy.is_set():
                        return
                    if time.monotonic() >= deadline or (cancelled and cancelled.is_set()):
                        return
                    sent = stream.write(pending)
                    if not sent:
                        failed.set()
                        return
                    pending = pending[sent:]
        except (OSError, ValueError):
            failed.set()

    threads = []
    try:
        for target, args in (
            (drain, (process.stdout, False)),
            (drain, (process.stderr, True)),
            (send, ()),
        ):
            thread = threading.Thread(
                target=target, args=args, name="sona-simulation-pipe", daemon=True
            )
            thread.start()
            threads.append(thread)

        while True:
            _check(deadline, cancelled)
            if overflow.is_set():
                raise _Stopped("limit_exceeded")
            if failed.is_set():
                raise _Stopped("runner_unavailable")
            # Keep the group leader unreaped until both output pipes have closed.
            if all(not thread.is_alive() for thread in threads) and process.poll() is not None:
                break
            time.sleep(0.005)
        _check(deadline, cancelled)
        if overflow.is_set():
            raise _Stopped("limit_exceeded")
        if noisy.is_set() or failed.is_set():
            raise _Stopped("runner_unavailable")
        return process.returncode, bytes(output)
    finally:
        failed.set()
        try:
            if process.returncode is None:
                _terminate_process_tree(process, job)
        finally:
            if job is not None:
                job.close()
            process.wait(timeout=1)
            for thread in threads:
                thread.join(timeout=0.25)
            if any(thread.is_alive() for thread in threads):
                raise _Stopped("runner_unavailable")
            for stream in (process.stdin, process.stdout, process.stderr):
                stream.close()


def _require(condition: bool) -> None:
    if not condition:
        raise _Stopped("runner_unavailable")


def _object(pairs: list[tuple]) -> dict:
    result = dict(pairs)
    _require(len(pairs) == len(result))
    return result


def _digest(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _same(value, expected) -> bool:
    # JSON numbers, booleans and null must never alias one another.
    return json.dumps(value, sort_keys=True, allow_nan=False) == json.dumps(
        expected, sort_keys=True
    )


def _world(row: dict, profile: str) -> None:
    _require(set(row) == {"profile", "grants", "fault", "terminal", "reason", "events", "stdout"})
    _require(row["profile"] == profile)
    _require(
        _same(
            row["grants"],
            {
                "console": True,
                "filesystem_read": True,
                "filesystem_write": profile != "write_denied",
            },
        )
    )
    _require(row["fault"] == ("storage_full" if profile == "storage_full" else None))
    events = row["events"]
    _require(isinstance(events, list) and len(events) <= _LIMITS["events"])
    prints = 0
    failure = None
    for i, event in enumerate(events, 1):
        _require(set(event) == {"sequence", "scope", "operation", "outcome"})
        _require(type(event["sequence"]) is int and event["sequence"] == i)
        op = event["operation"]
        _require(op in ("print", "fs.read_text", "fs.write_text", "fs.exists"))
        _require(event["scope"] == ("console" if op == "print" else "filesystem"))
        outcome = event["outcome"]
        _require(outcome in ("allowed", "failed", "denied"))
        if op == "print":
            _require(outcome == "allowed")
            prints += 1
        if op == "fs.write_text" and profile != "normal":
            _require(outcome != "allowed")
        if outcome != "allowed":
            _require(i == len(events))
            if outcome == "denied":
                _require(profile == "write_denied" and op == "fs.write_text")
            failure = (op, outcome)
    stdout = row["stdout"]
    _require(set(stdout) == {"bytes", "sha256"})
    size = stdout["bytes"]
    _require(type(size) is int and prints <= size <= _LIMITS["stdout_bytes"])
    _require(bool(re.fullmatch("sha256:[a-f0-9]{64}", stdout["sha256"])))
    _require((size == 0) == (prints == 0) == (stdout["sha256"] == _digest(b"")))
    if row["terminal"] == "completed":
        _require(row["reason"] is None and failure is None)
    else:
        _require(row["terminal"] == "program_failed")
        if failure == ("fs.write_text", "denied"):
            _require(row["reason"] == "write_denied")
        elif row["reason"] == "storage_full":
            _require(profile == "storage_full" and failure == ("fs.write_text", "failed"))
        else:
            _require(row["reason"] == "program_error")


def _check_save_game(worlds: list[dict]) -> None:
    """Revision 1 changes only writes; nothing can diverge before the first one."""
    normal, denied, full = worlds
    events = normal["events"]
    first = next((i for i, e in enumerate(events) if e["operation"] == "fs.write_text"), None)
    if first is None:
        for other in (denied, full):
            for key in ("events", "stdout", "terminal", "reason"):
                _require(other[key] == normal[key])
        return
    for other in (denied, full):
        trace = other["events"]
        _require(len(trace) == first + 1 and trace[:first] == events[:first])
        _require(trace[first]["operation"] == "fs.write_text")
    _require(denied["stdout"] == full["stdout"])
    # Each captured print appends at least LF to the shared pre-write output.
    later_prints = sum(e["operation"] == "print" for e in events[first + 1 :])
    if later_prints:
        _require(normal["stdout"]["bytes"] >= full["stdout"]["bytes"] + later_prints)
    else:
        _require(normal["stdout"] == full["stdout"])
    if events[first]["outcome"] == "allowed":
        _require(denied["reason"] == "write_denied" and full["reason"] == "storage_full")
    else:
        # Wrong arity fails before policy; invalid arguments may fail after denial.
        _require(full["reason"] == "program_error")


def _validate(raw: bytes, code: int, source: bytes) -> dict:
    _require(
        len(raw) <= _LIMITS["transport_bytes"] and raw.endswith(b"\n") and raw.count(b"\n") == 1
    )
    report = json.loads(raw.decode("utf-8"), object_pairs_hook=_object)
    if code == 1:
        _require(any(_same(report, _error(reason)) for reason in _REASONS))
        return report
    _require(code == 0 and isinstance(report, dict))
    _require(
        set(report)
        == set(_ENVELOPE)
        | {
            "status",
            "runtime",
            "source",
            "scenario",
            "limits",
            "worlds",
            "comparisons",
        }
    )
    _require(_same({k: report[k] for k in _ENVELOPE}, _ENVELOPE) and report["status"] == "ok")
    _require(_same(report["source"], {"bytes": len(source), "sha256": _digest(source)}))
    _require(
        _same(
            report["runtime"], {"engine": "native", "version": __version__, "bytecode_version": 1}
        )
    )
    _require(
        _same(report["scenario"], {"id": "save-game", "revision": 1, "inputs": ["level-24-v1"]})
    )
    _require(_same(report["limits"], _LIMITS))
    worlds = report["worlds"]
    comparisons = report["comparisons"]
    _require(isinstance(worlds, list) and len(worlds) == 3)
    _require(isinstance(comparisons, list) and len(comparisons) == 2)
    for row, profile in zip(worlds, ("normal", "write_denied", "storage_full"), strict=True):
        _world(row, profile)
    _check_save_game(worlds)
    normal = worlds[0]
    for row, diff in zip(worlds[1:], comparisons, strict=True):
        a, b = normal["events"], row["events"]
        first = next((i for i, (x, y) in enumerate(zip(a, b, strict=False), 1) if x != y), None)
        if first is None and len(a) != len(b):
            first = min(len(a), len(b)) + 1
        _require(
            _same(
                diff,
                {
                    "profile": row["profile"],
                    "available": True,
                    "first_difference": first,
                    "grants_changed": row["grants"] != normal["grants"],
                    "terminal_changed": (row["terminal"], row["reason"])
                    != (normal["terminal"], normal["reason"]),
                    "output_changed": row["stdout"] != normal["stdout"],
                },
            )
        )
    return report


def _snapshot(path: Path) -> bytes:
    if path.suffix.lower() != ".sona":
        raise ValueError
    path = _local_path(path)
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or not before.st_ino:
        raise ValueError
    if before.st_size > _LIMITS["source_bytes"]:
        raise _Stopped("limit_exceeded")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags | getattr(os, "O_NONBLOCK", 0))
    try:

        def unchanged(info: os.stat_result) -> bool:
            return (
                stat.S_ISREG(info.st_mode)
                and os.path.samestat(before, info)
                and (before.st_size, before.st_mtime_ns) == (info.st_size, info.st_mtime_ns)
            )

        if not unchanged(os.fstat(fd)):
            raise ValueError
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(_LIMITS["source_bytes"] + 1)
        if (
            not unchanged(os.fstat(fd))
            or not unchanged(path.lstat())
            or len(data) != before.st_size
        ):
            raise ValueError
        data.decode("utf-8", errors="strict")
        return data
    finally:
        os.close(fd)


def _installed_worker(deadline: float, cancelled: threading.Event | None) -> Path:
    """Use the explicitly selected Native installation, never project/PATH discovery."""
    _check(deadline, cancelled)
    native = Path(os.environ.get("SONA_NATIVE_BINARY", ""))
    suffix = ".exe" if os.name == "nt" else ""
    _require(native.is_absolute() and native.name in ("sona" + suffix, "sona-native" + suffix))
    _require(_local_path(native).is_file())
    worker = native.with_name("sona-simulation-worker" + suffix)
    _require(_local_path(worker).is_file() and not native.samefile(worker))
    code, raw = _exchange([str(native), "--version"], b"", deadline, cancelled, 128)
    _require(code == 0 and raw == f"Sona native {__version__}\n".encode("ascii"))
    return worker


def run_selected(
    path: Path,
    scenario: str,
    *,
    expected_digest: str | None = None,
    cancelled: threading.Event | None = None,
) -> dict:
    """Only CLI dispatch route: require an explicitly selected Native installation."""
    if scenario != "save-game":
        return _error("invalid_scenario")
    deadline = time.monotonic() + _LIMITS["elapsed_ms"] / 1000
    try:
        _check(deadline, cancelled)
        source = _snapshot(path)
        if expected_digest is not None and _digest(source) != expected_digest:
            return _error("invalid_source")
    except _Stopped as stop:
        return _error(str(stop))
    except (OSError, ValueError):
        return _error("invalid_source")
    return _simulate(source, deadline, cancelled)


def _simulate(
    source: bytes, deadline: float, cancelled: threading.Event | None
) -> dict:
    try:
        _check(deadline, cancelled)
        if not isinstance(source, bytes):
            return _error("invalid_source")
        if len(source) > _LIMITS["source_bytes"]:
            return _error("limit_exceeded")
        worker = _installed_worker(deadline, cancelled)
        _require(worker.is_absolute() and _local_path(worker).is_file())
        identity = worker.stat()
        if os.name == "nt":
            _require(worker.suffix.lower() == ".exe")
        code, version = _exchange([str(worker), "--version"], b"", deadline, cancelled, 128)
        greeting = f"Sona simulation-worker/1 {__version__}\n".encode("ascii")
        _require(code == 0 and version == greeting)
        current = _local_path(worker).stat()
        _require(
            os.path.samestat(current, identity)
            and current.st_size == identity.st_size
            and current.st_mtime_ns == identity.st_mtime_ns
        )
        code, raw = _exchange(
            [str(worker), "--snapshot-v1", "save-game"],
            len(source).to_bytes(4, "big") + source,
            deadline,
            cancelled,
            _LIMITS["transport_bytes"],
            greeting,
        )
        report = _validate(raw, code, source)
        _check(deadline, cancelled)
        return report
    except _Stopped as stop:
        return _error(str(stop))
    except KeyboardInterrupt:
        return _error("cancelled")
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, RuntimeError):
        return _error("runner_unavailable")
