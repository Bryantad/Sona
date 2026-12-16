"""
process - Process management for Sona stdlib

Provides process utilities:
- spawn: Spawn new process
- kill: Terminate process
- list: List running processes
"""

import csv
import json
import os
import signal as sig
import subprocess
import sys
from io import StringIO

from ._process_capture import (
    MAX_CAPTURE_OUTPUT_BYTES,
    OUTPUT_LIMIT_MESSAGE,
    capture_bounded_output,
)
from sona._process_tree import popen_managed_process_tree

_SPAWNED_PROCESSES = {}
MAX_RUN_OUTPUT_BYTES = MAX_CAPTURE_OUTPUT_BYTES
PROCESS_QUERY_TIMEOUT_SECONDS = 10


def _run_bounded_process_query(command):
    """Run an OS process query with bounded output and tree cleanup."""
    process, job = popen_managed_process_tree(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        shell=False,
        kill_on_close=False,
    )
    try:
        result = capture_bounded_output(
            process,
            PROCESS_QUERY_TIMEOUT_SECONDS,
            process_job=job,
        )
    finally:
        if job is not None:
            job.close()

    if result.output_exceeded:
        raise RuntimeError(
            f"Process query output exceeded {MAX_CAPTURE_OUTPUT_BYTES}-byte limit."
        )
    if result.timed_out:
        raise subprocess.TimeoutExpired(command, PROCESS_QUERY_TIMEOUT_SECONDS)
    return subprocess.CompletedProcess(
        command,
        result.returncode,
        stdout=result.stdout,
        stderr=result.stderr,
    )


def spawn(command, args=None, env=None, cwd=None):
    """
    Spawn new process.
    
    Args:
        command: Command to execute
        args: List of arguments
        env: Environment variables
        cwd: Working directory
    
    Returns:
        Process object with pid

    Standard output and error are inherited from the parent process. Use
    run_with_timeout() when command output must be collected.
    
    Example:
        proc = process.spawn("python", ["script.py"], cwd="/path")
        print(proc.pid)
    """
    args = args or []
    cmd = [command] + args
    
    proc = subprocess.Popen(
        cmd,
        env=env,
        cwd=cwd,
    )
    _SPAWNED_PROCESSES[proc.pid] = proc
    
    return {
        'pid': proc.pid,
        'process': proc
    }


def kill(pid, force=False):
    """
    Kill process by PID.
    
    Args:
        pid: Process ID
        force: On POSIX, use SIGKILL instead of SIGTERM. Windows process
            termination is immediate for either value.
    
    Returns:
        True if successful
    
    Example:
        process.kill(1234)
    """
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        return False
    if not isinstance(force, bool):
        return False
    try:
        if sys.platform == 'win32':
            import ctypes
            from ctypes import wintypes

            kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel32.OpenProcess.argtypes = (
                wintypes.DWORD,
                wintypes.BOOL,
                wintypes.DWORD,
            )
            kernel32.OpenProcess.restype = wintypes.HANDLE
            kernel32.TerminateProcess.argtypes = (wintypes.HANDLE, wintypes.UINT)
            kernel32.TerminateProcess.restype = wintypes.BOOL
            kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
            kernel32.CloseHandle.restype = wintypes.BOOL

            handle = kernel32.OpenProcess(0x0001, False, pid)
            if not handle:
                return False
            try:
                return bool(kernel32.TerminateProcess(handle, 0))
            finally:
                kernel32.CloseHandle(handle)
        else:
            signal = sig.SIGKILL if force else sig.SIGTERM
            os.kill(pid, signal)
            return True
    except Exception:
        return False


def exists(pid):
    """
    Check if process exists.
    
    Args:
        pid: Process ID
    
    Returns:
        True if exists
    
    Example:
        if process.exists(1234):
            print("Running")
    """
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        return False
    try:
        if sys.platform == 'win32':
            result = subprocess.run(
                ['tasklist', '/FI', f'PID eq {pid}', '/FO', 'CSV', '/NH'],
                capture_output=True,
                text=True,
                check=False,
                timeout=PROCESS_QUERY_TIMEOUT_SECONDS,
            )
            if result.returncode != 0:
                return False
            for row in csv.reader(StringIO(result.stdout)):
                if len(row) > 1 and row[1].isdigit() and int(row[1]) == pid:
                    return True
            return False
        else:
            os.kill(pid, 0)
            return True
    except PermissionError:
        # POSIX signal 0 reports EPERM when the process exists but belongs
        # to another user; existence does not imply permission to signal it.
        return True
    except (OSError, ProcessLookupError, subprocess.SubprocessError):
        return False


def current_pid():
    """
    Get current process ID.
    
    Returns:
        Process ID
    
    Example:
        pid = process.current_pid()
    """
    return os.getpid()


def parent_pid():
    """
    Get parent process ID.
    
    Returns:
        Parent process ID
    
    Example:
        ppid = process.parent_pid()
    """
    return os.getppid()


def wait(pid, timeout=None):
    """
    Wait for process to complete.
    
    Args:
        pid: Process ID
        timeout: Timeout in seconds
    
    Returns:
        Exit code for a process started by process.spawn().

    Raises:
        ValueError: If the PID was not started by process.spawn().
        TimeoutError: If the managed process does not exit before timeout.
    
    Example:
        code = process.wait(1234, timeout=10)
    """
    proc = _SPAWNED_PROCESSES.get(pid)
    if proc is None:
        raise ValueError("process.wait requires a PID returned by process.spawn()")
    try:
        return proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError(f"Process {pid} did not exit within {timeout}s") from exc
    finally:
        if proc.poll() is not None:
            _SPAWNED_PROCESSES.pop(pid, None)


def run_with_timeout(command, timeout, args=None):
    """
    Run process with timeout.
    
    Args:
        command: Command to execute
        timeout: Timeout in seconds
        args: Command arguments
    
    Returns:
        Dictionary with output and code

    The combined captured stdout and stderr are limited to 1 MiB. A child
    exceeding that limit is terminated and returns code -1 with a limit error.
    
    Example:
        result = process.run_with_timeout("sleep", 2, ["10"])
    """
    args = args or []
    cmd = [command] + args

    proc, job = popen_managed_process_tree(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        shell=False,
        kill_on_close=False,
    )
    try:
        capture = capture_bounded_output(proc, timeout, process_job=job)
    finally:
        if job is not None:
            job.close()
    if capture.output_exceeded:
        return {"stdout": "", "stderr": OUTPUT_LIMIT_MESSAGE, "code": -1}
    if capture.timed_out:
        return {
            'stdout': '',
            'stderr': f'Timeout after {timeout}s',
            'code': -1
        }
    return {
        "stdout": capture.stdout,
        "stderr": capture.stderr,
        "code": capture.returncode,
    }


def get_children(pid):
    """
    Get child processes of a process.
    
    Args:
        pid: Parent process ID
    
    Returns:
        List of child PIDs

    
    Example:
        children = process.get_children(1234)
    """
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        return []

    if sys.platform == 'win32':
        query = (
            "$ErrorActionPreference = 'Stop'; "
            f"$ids = @(Get-CimInstance -ClassName Win32_Process "
            f"-Filter 'ParentProcessId = {pid}' | "
            "Select-Object -ExpandProperty ProcessId); "
            "ConvertTo-Json -InputObject $ids -Compress"
        )
        result = _run_bounded_process_query(
            ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', query]
        )
        if result.returncode != 0:
            raise RuntimeError("Unable to query child processes through Windows CIM")
        output = result.stdout.strip()
        if not output:
            return []
        try:
            children = json.loads(output)
        except json.JSONDecodeError as exc:
            raise RuntimeError("Windows CIM returned invalid child-process data") from exc
        if isinstance(children, int) and not isinstance(children, bool):
            children = [children]
        if not isinstance(children, list) or any(
            isinstance(child, bool) or not isinstance(child, int) or child <= 0
            for child in children
        ):
            raise RuntimeError("Windows CIM returned invalid child-process data")
        return children

    result = _run_bounded_process_query(['pgrep', '-P', str(pid)])
    if result.returncode == 1 and not result.stdout.strip():
        return []
    if result.returncode != 0:
        raise RuntimeError("Unable to query child processes with pgrep")
    try:
        children = [int(value) for value in result.stdout.split()]
    except ValueError as exc:
        raise RuntimeError("pgrep returned invalid child-process data") from exc
    if any(child <= 0 for child in children):
        raise RuntimeError("pgrep returned invalid child-process data")
    return children


def terminate(proc):
    """
    Gracefully terminate process object.
    
    Args:
        proc: Process object from spawn()
    
    Example:
        proc = process.spawn("python", ["server.py"])
        process.terminate(proc['process'])
    """
    if hasattr(proc, 'terminate'):
        try:
            proc.terminate()
            proc.wait()
        finally:
            pid = getattr(proc, 'pid', None)
            if _SPAWNED_PROCESSES.get(pid) is proc:
                _SPAWNED_PROCESSES.pop(pid, None)


def get_info(pid):
    """
    Get process information.
    
    Args:
        pid: Process ID
    
    Returns:
        Dictionary with process info
    
    Example:
        info = process.get_info(1234)
    """
    if not exists(pid):
        return None
    
    info = {'pid': pid}
    
    if sys.platform == 'win32':
        try:
            result = subprocess.run(
                ['tasklist', '/FI', f'PID eq {pid}', '/FO', 'CSV', '/NH'],
                capture_output=True,
                text=True,
                timeout=PROCESS_QUERY_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            return info
        if result.returncode == 0 and result.stdout:
            for row in csv.reader(StringIO(result.stdout)):
                if len(row) > 1 and row[1].isdigit() and int(row[1]) == pid:
                    info['name'] = row[0]
                    break
    else:
        try:
            result = subprocess.run(
                ['ps', '-p', str(pid), '-o', 'comm='],
                capture_output=True,
                text=True,
                timeout=PROCESS_QUERY_TIMEOUT_SECONDS,
            )
        except subprocess.TimeoutExpired:
            return info
        if result.stdout:
            info['name'] = result.stdout.strip()
    
    return info


def is_running(pid):
    """
    Check if process is running (alias for exists).
    
    Args:
        pid: Process ID
    
    Returns:
        True if running
    
    Example:
        if process.is_running(1234):
            print("Active")
    """
    return exists(pid)


def exit_code(pid):
    """
    Get exit code of completed process.
    
    Args:
        pid: Process ID
    
    Returns:
        Exit code or None if still running

    Raises:
        ValueError: If the PID is not a currently managed child from
            process.spawn(), or it was already reaped by process.wait().
    
    Example:
        code = process.exit_code(1234)
    """
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        raise ValueError("process.exit_code requires a PID returned by process.spawn()")
    proc = _SPAWNED_PROCESSES.get(pid)
    if proc is None:
        raise ValueError("process.exit_code requires a PID returned by process.spawn()")

    code = proc.poll()
    if code is None:
        return None

    # poll() observes and reaps a completed child; discard it so later calls
    # cannot mistake a previously consumed result for a live managed process.
    _SPAWNED_PROCESSES.pop(pid, None)
    return code


__all__ = [
    'spawn', 'kill', 'exists', 'current_pid', 'parent_pid',
    'wait', 'run_with_timeout', 'get_children', 'terminate',
    'get_info', 'is_running', 'exit_code'
]
