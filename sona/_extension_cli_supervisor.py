"""Private supervisor that keeps the CLI process tree owned until VS Code accepts it."""

from __future__ import annotations

import contextlib
import json
import os
import signal
import subprocess
import sys
import threading
from queue import Empty, Queue

from ._process_tree import _WindowsProcessJob, popen_managed_process_tree


def _write_event(event: dict[str, int | str]) -> None:
    payload = (json.dumps(event, separators=(",", ":")) + "\n").encode("utf-8")
    view = memoryview(payload)
    while view:
        written = os.write(4, view)
        view = view[written:]


def _terminate(process: subprocess.Popen[bytes], job: _WindowsProcessJob | None) -> None:
    if job is not None:
        job.terminate()
        return
    if os.name != "nt":
        os.killpg(os.getpgrp(), signal.SIGKILL)
    elif process.poll() is None:
        process.kill()


def _run(command: list[str]) -> int:
    if os.name == "nt":
        process, job = popen_managed_process_tree(
            command,
            stdin=None,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            kill_on_close=True,
        )
    else:
        process = subprocess.Popen(
            command,
            stdin=None,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            start_new_session=False,
        )
        job = None

    counts = {"stdout": 0, "stderr": 0}
    copy_errors: list[BaseException] = []
    count_lock = threading.Lock()

    def copy_stream(name: str, source, destination) -> None:
        try:
            while True:
                # os.read returns any available bytes; BufferedReader.read may
                # wait for the full requested size while a descendant keeps
                # the inherited pipe open, hiding a final over-limit chunk.
                chunk = os.read(source.fileno(), 64 * 1024)
                if not chunk:
                    break
                destination.write(chunk)
                destination.flush()
                with count_lock:
                    counts[name] += len(chunk)
        except BaseException as exc:
            copy_errors.append(exc)

    assert process.stdout is not None and process.stderr is not None
    readers = [
        threading.Thread(
            target=copy_stream,
            args=("stdout", process.stdout, sys.stdout.buffer),
            daemon=True,
        ),
        threading.Thread(
            target=copy_stream,
            args=("stderr", process.stderr, sys.stderr.buffer),
            daemon=True,
        ),
    ]
    for reader in readers:
        reader.start()

    commands: Queue[bytes] = Queue(maxsize=1)

    def receive_control() -> None:
        with os.fdopen(3, "rb", buffering=0, closefd=False) as control:
            commands.put(control.readline(65))

    control_reader = threading.Thread(target=receive_control, daemon=True)
    control_reader.start()
    terminate_requested = False

    try:
        while process.poll() is None:
            try:
                command = commands.get(timeout=0.05)
            except Empty:
                continue
            if command == b"terminate\n":
                terminate_requested = True
                _terminate(process, job)
                break
            if command == b"":
                # Loss of the controlling extension host must not orphan the
                # CLI or its descendants. A clean success always receives an
                # explicit release command, so EOF is an abort signal.
                terminate_requested = True
                _terminate(process, job)
                break
            if command:
                _terminate(process, job)
                break
        code = process.wait()
        # Descendants may retain the captured pipes after the direct CLI exits.
        # Keep the Windows Job Object and the supervisor alive until those pipes
        # reach EOF, or until the extension aborts this supervisor.
        while any(reader.is_alive() for reader in readers):
            for reader in readers:
                reader.join(timeout=0.05)
            if not terminate_requested:
                try:
                    command = commands.get_nowait()
                except Empty:
                    continue
                if command == b"terminate\n":
                    terminate_requested = True
                    _terminate(process, job)
                elif command == b"":
                    terminate_requested = True
                    _terminate(process, job)
                elif command:
                    _terminate(process, job)
        if copy_errors:
            _terminate(process, job)
            return 1

        if terminate_requested:
            if job is not None:
                job.close()
            _write_event({"schema": 1, "type": "terminated"})
            return code

        with count_lock:
            total_bytes = counts["stdout"] + counts["stderr"]
        _write_event({"schema": 1, "type": "complete", "code": code, "bytes": total_bytes})
        response = commands.get()
        control_reader.join(timeout=0.5)
        if response != b"release\n":
            _terminate(process, job)
            process.wait()
            if job is not None:
                job.close()
            _write_event({"schema": 1, "type": "terminated"})
            return 1

        if job is not None:
            try:
                job.release()
            except OSError:
                # Closing a still kill-on-close job is safer than leaving an
                # unverified process tree detached from its owner.
                job.close()
                _write_event({"schema": 1, "type": "release_error"})
                return 1
            job.close()
        return code
    except BaseException:
        try:
            _terminate(process, job)
        finally:
            if job is not None:
                job.close()
        return 1


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] != "--" or len(args) < 2:
        return 2
    try:
        return _run([sys.executable, *args[1:]])
    except BaseException:
        # Keep implementation details and raw OS errors out of extension output.
        try:
            sys.stderr.write("Sona could not establish its managed CLI process.\n")
            sys.stderr.flush()
        except OSError:
            pass
        with contextlib.suppress(OSError):
            _write_event({"schema": 1, "type": "launch_error"})
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
