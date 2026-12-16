"""
shell - Shell command execution for Sona stdlib

Provides shell utilities:
- run: Execute shell commands
- capture: Capture command output
- background: Run in background
"""

import os
import shlex
import shutil
import subprocess
import threading
import time
from contextlib import suppress

from sona._process_tree import (
    _terminate_process_tree,
    _WindowsProcessJob,
    popen_managed_process_tree,
    process_tree_popen_options,
)

from ._process_capture import OUTPUT_LIMIT_MESSAGE, capture_bounded_output


def run(command, shell=True, check=True, timeout=None):
    """
    Run shell command.

    Args:
        command: Command to execute
        shell: Use shell (default True)
        check: Raise error on failure
        timeout: Command timeout in seconds

    Returns:
        Exit code

    Example:
        code = shell.run("ls -la")
    """
    if timeout is None:
        try:
            result = subprocess.run(command, shell=shell, check=check)
            return result.returncode
        except subprocess.CalledProcessError as e:
            return e.returncode

    process, job = popen_managed_process_tree(
        command,
        shell=shell,
    )
    try:
        try:
            return process.wait(timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            try:
                _terminate_process_tree(process, job)
            finally:
                if process.poll() is None:
                    process.wait()
            raise RuntimeError(f"Command timed out after {timeout}s") from exc
        except BaseException:
            try:
                _terminate_process_tree(process, job)
            finally:
                if process.poll() is None:
                    process.wait()
            raise
    finally:
        if job is not None:
            job.close()


def capture(command, shell=True, timeout=None):
    """
    Run command and capture output.

    Args:
        command: Command to execute
        shell: Use shell (default True)
        timeout: Command timeout in seconds

    Returns:
        Dictionary with stdout, stderr, code

    Example:
        result = shell.capture("echo 'hello'")
        # {"stdout": "hello\\n", "stderr": "", "code": 0}
    """
    proc, job = popen_managed_process_tree(
        command,
        shell=shell,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        kill_on_close=False,
    )
    try:
        result = capture_bounded_output(proc, timeout, process_job=job)
    finally:
        if job is not None:
            job.close()
    if result.output_exceeded:
        return {"stdout": "", "stderr": OUTPUT_LIMIT_MESSAGE, "code": -1}
    if result.timed_out:
        raise RuntimeError(f"Command timed out after {timeout}s")
    return {
        "stdout": result.stdout,
        "stderr": result.stderr,
        "code": result.returncode,
    }


def background(command, shell=True):
    """
    Run command in background.

    Args:
        command: Command to execute
        shell: Use shell (default True)

    Returns:
        Process object

    Standard output and error are inherited from the parent process. Use
    ``capture`` when command output must be collected.

    Example:
        proc = shell.background("python server.py")
        # Later: proc.terminate()
    """
    return subprocess.Popen(command, shell=shell)


def which(command):
    """
    Find command in PATH.

    Args:
        command: Command name

    Returns:
        Full path or None

    Example:
        python_path = shell.which("python")
    """
    return shutil.which(command)


def exists(command):
    """
    Check if command exists.

    Args:
        command: Command name

    Returns:
        True if exists

    Example:
        has_git = shell.exists("git")
    """
    return which(command) is not None


def pipe(commands, shell=True, timeout=None):
    """
    Pipe multiple commands together.

    Args:
        commands: List of commands
        shell: Use shell (default True)
        timeout: Command timeout in seconds

    Returns:
        Dictionary with final stdout, stderr, code

    Example:
        result = shell.pipe(["echo hello", "grep ell"])
    """
    processes = []
    process_jobs: list[_WindowsProcessJob | None] = []
    pipeline_terminated = False
    termination_lock = threading.Lock()
    if not commands:
        raise ValueError("commands must contain at least one command")

    deadline = None if timeout is None else time.monotonic() + timeout

    def remaining_time() -> float | None:
        return None if deadline is None else max(0.0, deadline - time.monotonic())

    try:
        for index, cmd in enumerate(commands):
            stdin = processes[-1].stdout if processes else None
            proc, job = popen_managed_process_tree(
                cmd,
                shell=shell,
                stdin=stdin,
                stdout=subprocess.PIPE,
                # Intermediate stderr follows normal pipeline behavior and is
                # inherited; only the final command's stderr is returned.
                stderr=subprocess.PIPE if index == len(commands) - 1 else None,
                kill_on_close=False,
            )
            processes.append(proc)
            process_jobs.append(job)
            if len(processes) > 1 and processes[-2].stdout is not None:
                # The downstream child owns its duplicated stdin handle now.
                processes[-2].stdout.close()

        def stop_pipeline() -> None:
            nonlocal pipeline_terminated
            with termination_lock:
                if pipeline_terminated:
                    return
                termination_error: OSError | None = None
                for child, job in reversed(list(zip(processes, process_jobs, strict=True))):
                    try:
                        _terminate_process_tree(child, job)
                    except OSError as exc:
                        if termination_error is None:
                            termination_error = exc
                if termination_error is not None:
                    raise termination_error
                pipeline_terminated = True

        wait_timeout = remaining_time()
        captured = capture_bounded_output(
            processes[-1],
            wait_timeout,
            on_abort=stop_pipeline,
            process_job=process_jobs[-1],
        )
        if captured.timed_out:
            raise subprocess.TimeoutExpired(processes[-1].args, wait_timeout)
        if captured.output_exceeded:
            for child in reversed(processes[:-1]):
                try:
                    child.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
            return {
                "stdout": "",
                "stderr": OUTPUT_LIMIT_MESSAGE,
                "code": -1,
            }
        for process in reversed(processes[:-1]):
            process.wait(timeout=remaining_time())

        return {
            "stdout": captured.stdout,
            "stderr": captured.stderr,
            "code": processes[-1].returncode,
        }
    except BaseException:
        # Any failure after a child starts must not leave pipeline children
        # running or holding pipe handles after the caller receives the error.
        if not pipeline_terminated:
            for process, job in reversed(list(zip(processes, process_jobs, strict=True))):
                with suppress(OSError):
                    _terminate_process_tree(process, job)
        for process in reversed(processes):
            if process.poll() is None:
                try:
                    process.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
        raise
    finally:
        for job in process_jobs:
            if job is not None:
                job.close()
        for process in processes:
            for stream in (process.stdin, process.stdout, process.stderr):
                if stream is not None and not stream.closed:
                    stream.close()


def env_var(name, default=None):
    """
    Get environment variable.

    Args:
        name: Variable name
        default: Default value if not found

    Returns:
        Variable value or default

    Example:
        path = shell.env_var("PATH")
    """
    import os

    return os.environ.get(name, default)


def set_env(name, value):
    """
    Set environment variable.

    Args:
        name: Variable name
        value: Variable value

    Example:
        shell.set_env("MY_VAR", "value")
    """
    import os

    os.environ[name] = str(value)


def cwd():
    """
    Get current working directory.

    Returns:
        Current directory path

    Example:
        current = shell.cwd()
    """
    import os

    return os.getcwd()


def cd(path):
    """
    Change current directory.

    Args:
        path: Directory path

    Example:
        shell.cd("/tmp")
    """
    import os

    os.chdir(path)


def quote(arg):
    """
    Quote shell argument safely.

    Args:
        arg: Argument to quote

    Returns:
        Quoted argument

    Example:
        safe = shell.quote("file with spaces.txt")
    """
    return shlex.quote(str(arg))


def split(command):
    """
    Split command into arguments.

    Args:
        command: Command string

    Returns:
        List of arguments

    Example:
        args = shell.split('echo "hello world"')
        # ['echo', 'hello world']
    """
    return shlex.split(command)


def execute(command, cwd=None, env=None, timeout=None):
    """
    Execute command with custom environment/directory.

    Args:
        command: Command to execute
        cwd: Working directory
        env: Environment variables dict
        timeout: Timeout in seconds

    Returns:
        Dictionary with stdout, stderr, code

    Example:
        result = shell.execute("ls", cwd="/tmp")
    """
    process, job = popen_managed_process_tree(
        command,
        shell=True,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        kill_on_close=False,
    )
    try:
        result = capture_bounded_output(process, timeout, process_job=job)
    finally:
        if job is not None:
            job.close()
    if result.output_exceeded:
        return {"stdout": "", "stderr": OUTPUT_LIMIT_MESSAGE, "code": -1}
    if result.timed_out:
        raise subprocess.TimeoutExpired(command, timeout)
    return {
        "stdout": result.stdout,
        "stderr": result.stderr,
        "code": result.returncode,
    }


def interactive(command):
    """
    Run command with interactive I/O.

    Args:
        command: Command to execute

    Returns:
        Exit code

    Example:
        shell.interactive("python")
    """
    result = subprocess.run(command, shell=True)
    return result.returncode


__all__ = [
    "background",
    "capture",
    "cd",
    "cwd",
    "env_var",
    "execute",
    "exists",
    "interactive",
    "pipe",
    "quote",
    "run",
    "set_env",
    "split",
    "which",
]
