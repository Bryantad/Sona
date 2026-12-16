"""Private process-tree supervision for bounded Sona subprocess operations."""

from __future__ import annotations

import contextlib
import os
import signal
import subprocess


class _WindowsProcessJob:
    """Own a Windows subprocess tree; terminate it only when explicitly asked."""

    def __init__(self, process: subprocess.Popen[bytes], *, kill_on_close: bool = True) -> None:
        import ctypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateJobObjectW.restype = ctypes.c_void_p
        kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
        kernel32.SetInformationJobObject.restype = ctypes.c_int
        kernel32.SetInformationJobObject.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_void_p,
            ctypes.c_uint32,
        ]
        kernel32.AssignProcessToJobObject.restype = ctypes.c_int
        kernel32.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        kernel32.TerminateJobObject.restype = ctypes.c_int
        kernel32.TerminateJobObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        kernel32.CloseHandle.restype = ctypes.c_int
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        self._kernel32 = kernel32
        self._handle = kernel32.CreateJobObjectW(None, None)
        if not self._handle:
            raise ctypes.WinError(ctypes.get_last_error())

        class IoCounters(ctypes.Structure):
            _fields_ = [
                (name, ctypes.c_ulonglong)
                for name in (
                    "ReadOperationCount",
                    "WriteOperationCount",
                    "OtherOperationCount",
                    "ReadTransferCount",
                    "WriteTransferCount",
                    "OtherTransferCount",
                )
            ]

        class BasicLimits(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_longlong),
                ("PerJobUserTimeLimit", ctypes.c_longlong),
                ("LimitFlags", ctypes.c_uint32),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", ctypes.c_uint32),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", ctypes.c_uint32),
                ("SchedulingClass", ctypes.c_uint32),
            ]

        class ExtendedLimits(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", BasicLimits),
                ("IoInfo", IoCounters),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        limits = ExtendedLimits()
        if kill_on_close:
            limits.BasicLimitInformation.LimitFlags = 0x00002000  # KILL_ON_JOB_CLOSE
        self._limits = limits
        self._limits_size = ctypes.sizeof(ExtendedLimits)
        if not kernel32.SetInformationJobObject(
            self._handle, 9, ctypes.byref(self._limits), self._limits_size
        ) or not kernel32.AssignProcessToJobObject(self._handle, ctypes.c_void_p(process._handle)):
            error = ctypes.WinError(ctypes.get_last_error())
            self.close()
            if process.poll() is None:
                process.kill()
            process.wait()
            raise error

    def terminate(self) -> None:
        if self._handle and not self._kernel32.TerminateJobObject(self._handle, 1):
            import ctypes

            raise ctypes.WinError(ctypes.get_last_error())

    def release(self) -> None:
        """Clear kill-on-close before closing a job after accepted success."""
        if not self._handle:
            return
        import ctypes

        self._limits.BasicLimitInformation.LimitFlags &= ~0x00002000
        if not self._kernel32.SetInformationJobObject(
            self._handle,
            9,
            ctypes.byref(self._limits),
            self._limits_size,
        ):
            raise ctypes.WinError(ctypes.get_last_error())

    def close(self) -> None:
        if self._handle:
            self._kernel32.CloseHandle(self._handle)
            self._handle = None


def process_tree_popen_options() -> dict[str, int | bool]:
    """Create an independently terminable process group for a captured child."""
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


def popen_managed_process_tree(
    *args: object, kill_on_close: bool = False, **kwargs: object
) -> tuple[subprocess.Popen[bytes], _WindowsProcessJob | None]:
    """Start a child whose descendants can be terminated as one bounded unit."""
    if os.name != "nt":
        kwargs.setdefault("start_new_session", True)
        return subprocess.Popen(*args, **kwargs), None  # type: ignore[arg-type]

    creationflags = int(kwargs.pop("creationflags", 0))
    process = subprocess.Popen(
        *args,
        **kwargs,
        creationflags=(
            creationflags
            | subprocess.CREATE_NEW_PROCESS_GROUP
            | 0x00000004  # CREATE_SUSPENDED is not exported by subprocess.
        ),
    )
    job: _WindowsProcessJob | None = None
    try:
        # The child cannot spawn descendants until it is assigned to the job.
        job = _WindowsProcessJob(process, kill_on_close=kill_on_close)
        _resume_suspended_process(process.pid)
        return process, job
    except BaseException:
        if job is not None:
            with contextlib.suppress(OSError):
                job.terminate()
            job.close()
        elif process.poll() is None:
            with contextlib.suppress(OSError):
                process.kill()
        process.wait()
        raise


def _resume_suspended_process(process_id: int) -> None:
    """Resume the sole primary thread of a newly-created suspended process."""
    import ctypes

    class ThreadEntry32(ctypes.Structure):
        _fields_ = [
            ("dwSize", ctypes.c_uint32),
            ("cntUsage", ctypes.c_uint32),
            ("th32ThreadID", ctypes.c_uint32),
            ("th32OwnerProcessID", ctypes.c_uint32),
            ("tpBasePri", ctypes.c_int32),
            ("tpDeltaPri", ctypes.c_int32),
            ("dwFlags", ctypes.c_uint32),
        ]

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    kernel32.CreateToolhelp32Snapshot.argtypes = [ctypes.c_uint32, ctypes.c_uint32]
    kernel32.Thread32First.restype = ctypes.c_int
    kernel32.Thread32First.argtypes = [ctypes.c_void_p, ctypes.POINTER(ThreadEntry32)]
    kernel32.Thread32Next.restype = ctypes.c_int
    kernel32.Thread32Next.argtypes = [ctypes.c_void_p, ctypes.POINTER(ThreadEntry32)]
    kernel32.OpenThread.restype = ctypes.c_void_p
    kernel32.OpenThread.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
    kernel32.ResumeThread.restype = ctypes.c_uint32
    kernel32.ResumeThread.argtypes = [ctypes.c_void_p]
    kernel32.CloseHandle.restype = ctypes.c_int
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]

    snapshot = kernel32.CreateToolhelp32Snapshot(0x00000004, 0)
    invalid_handle = ctypes.c_void_p(-1).value
    if snapshot in (None, invalid_handle):
        raise ctypes.WinError(ctypes.get_last_error())
    thread_handle = None
    try:
        entry = ThreadEntry32()
        entry.dwSize = ctypes.sizeof(entry)
        found = kernel32.Thread32First(snapshot, ctypes.byref(entry))
        while found:
            if entry.th32OwnerProcessID == process_id:
                thread_handle = kernel32.OpenThread(
                    0x0002, False, entry.th32ThreadID  # THREAD_SUSPEND_RESUME
                )
                if not thread_handle:
                    raise ctypes.WinError(ctypes.get_last_error())
                break
            found = kernel32.Thread32Next(snapshot, ctypes.byref(entry))
        if thread_handle is None:
            raise OSError("could not locate suspended child process thread")
        previous_suspend_count = kernel32.ResumeThread(thread_handle)
        if previous_suspend_count == 0xFFFFFFFF:
            raise ctypes.WinError(ctypes.get_last_error())
        if previous_suspend_count != 1:
            raise OSError("unexpected suspended child process thread state")
    finally:
        if thread_handle:
            kernel32.CloseHandle(thread_handle)
        kernel32.CloseHandle(snapshot)


def _terminate_process_tree(
    process: subprocess.Popen[bytes], job: _WindowsProcessJob | None
) -> None:
    if job is not None:
        try:
            job.terminate()
        except OSError:
            if process.poll() is None:
                with contextlib.suppress(OSError):
                    process.kill()
            raise
    elif os.name == "nt":
        if process.poll() is None:
            process.kill()
    else:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
