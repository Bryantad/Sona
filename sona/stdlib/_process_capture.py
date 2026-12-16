"""Bounded capture helpers for standard-library child-process APIs."""

from __future__ import annotations

import locale
import os
import subprocess
import threading
import time
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass

from sona._process_tree import (
    _terminate_process_tree,
    _WindowsProcessJob,
)

MAX_CAPTURE_OUTPUT_BYTES = 1_048_576
OUTPUT_LIMIT_MESSAGE = f"Process output exceeded {MAX_CAPTURE_OUTPUT_BYTES}-byte limit."
_READ_CHUNK_BYTES = 16_384


@dataclass(frozen=True)
class BoundedCaptureResult:
    stdout: str
    stderr: str
    returncode: int
    timed_out: bool = False
    output_exceeded: bool = False


def capture_bounded_output(
    process: subprocess.Popen,
    timeout: float | None,
    *,
    on_abort: Callable[[], None] | None = None,
    process_job: _WindowsProcessJob | None = None,
) -> BoundedCaptureResult:
    """Drain both pipes with one byte ceiling, terminating on overflow/timeout."""
    assert process.stdout is not None and process.stderr is not None
    if os.name == "nt" and process_job is None:
        raise RuntimeError("Windows bounded capture requires a pre-attached process job")
    job = process_job
    output = {"stdout": bytearray(), "stderr": bytearray()}
    output_bytes = 0
    output_lock = threading.Lock()
    output_exceeded = threading.Event()
    capture_stopped = threading.Event()
    termination_errors: list[BaseException] = []
    deadline = None if timeout is None else time.monotonic() + timeout

    def terminate_all() -> None:
        capture_stopped.set()
        if on_abort is not None:
            # A caller that supplies on_abort owns termination of the complete
            # operation (which may include more than this direct child).
            on_abort()
        else:
            _terminate_process_tree(process, job)

    def capture_stream(name: str, stream) -> None:
        nonlocal output_bytes
        while True:
            if capture_stopped.is_set():
                return
            chunk = stream.read(_READ_CHUNK_BYTES)
            if not chunk:
                return
            with output_lock:
                if capture_stopped.is_set():
                    return
                remaining = MAX_CAPTURE_OUTPUT_BYTES - output_bytes
                kept = min(len(chunk), remaining)
                output[name].extend(chunk[:kept])
                output_bytes += kept
                if kept < len(chunk):
                    output_exceeded.set()
                    capture_stopped.set()
            if output_exceeded.is_set():
                try:
                    terminate_all()
                except BaseException as exc:
                    with output_lock:
                        termination_errors.append(exc)
                    # Do not leave this child blocked writing to a pipe whose
                    # reader has stopped, even if tree cleanup was rejected.
                    with suppress(OSError):
                        process.kill()
                return

    readers = [
        threading.Thread(target=capture_stream, args=(name, stream), daemon=True)
        for name, stream in (("stdout", process.stdout), ("stderr", process.stderr))
    ]
    for reader in readers:
        reader.start()

    timed_out = False
    try:
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        terminate_all()
        process.wait()
    except BaseException:
        terminate_all()
        process.wait()
        raise
    finally:
        for reader in readers:
            if output_exceeded.is_set():
                reader.join(timeout=1)
            else:
                remaining = None if deadline is None else max(0.0, deadline - time.monotonic())
                reader.join(timeout=remaining)

    if any(reader.is_alive() for reader in readers):
        timed_out = True
        terminate_all()
        for reader in readers:
            reader.join(timeout=0.1)

    if termination_errors:
        raise termination_errors[0]

    if output_exceeded.is_set():
        return BoundedCaptureResult("", OUTPUT_LIMIT_MESSAGE, -1, output_exceeded=True)
    if timed_out:
        return BoundedCaptureResult("", "", -1, timed_out=True)

    encoding = locale.getpreferredencoding(False)

    def decode(value: bytearray) -> str:
        return (
            bytes(value)
            .decode(encoding, errors="replace")
            .replace("\r\n", "\n")
            .replace("\r", "\n")
        )

    return BoundedCaptureResult(
        decode(output["stdout"]), decode(output["stderr"]), process.returncode or 0
    )
