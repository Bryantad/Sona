"""Interpreter-bound capabilities for standard-library effects."""

from __future__ import annotations

import errno
import ntpath
import os
import shutil
import stat
import time
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

from .errors import StdlibError

_SECRET_NAMES = {
    ".env",
    ".npmrc",
    ".pypirc",
    "credentials",
    "credentials.json",
    "id_rsa",
    "id_ed25519",
}


def _is_secret_name(value: str) -> bool:
    name = value.lower()
    return name in _SECRET_NAMES or name.startswith(".env.")


@dataclass(frozen=True)
class RuntimeCapabilities:
    filesystem_read: bool = True
    filesystem_write: bool = True
    network: bool = True
    console_input: bool = True
    console_output: bool = True


class StdlibRuntimeContext:
    def __init__(self, interpreter=None) -> None:
        self.interpreter = interpreter
        self.project_root = Path(
            getattr(interpreter, "project_root", Path.cwd())
        ).resolve()
        self._initial_safe_mode = bool(getattr(interpreter, "safe_mode", False))
        self._configured_capabilities = getattr(interpreter, "stdlib_capabilities", None)
        self._safe_root_final_path = None
        if self.safe_mode and os.name == "nt":
            self._refresh_windows_safe_root()

    @property
    def safe_mode(self) -> bool:
        """Read the interpreter's current mode so cached bridges cannot stay permissive."""
        return bool(getattr(self.interpreter, "safe_mode", self._initial_safe_mode))

    @property
    def capabilities(self) -> RuntimeCapabilities:
        if self._configured_capabilities is not None:
            return self._configured_capabilities
        safe_mode = self.safe_mode
        return RuntimeCapabilities(
            filesystem_read=True,
            filesystem_write=not safe_mode,
            network=not safe_mode,
            console_input=True,
            console_output=True,
        )

    @capabilities.setter
    def capabilities(self, value: RuntimeCapabilities) -> None:
        self._configured_capabilities = value

    def _refresh_windows_safe_root(self) -> None:
        try:
            self._safe_root_final_path = self._windows_final_path(
                self.project_root,
                directory=True,
            )
        except OSError:
            # A missing canonical root fails closed in the handle-based helpers.
            self._safe_root_final_path = None

    def _ensure_windows_safe_root(self, operation: str, target: object) -> None:
        expected_root = self._safe_root_final_path
        try:
            current_root = self._windows_final_path(
                self.project_root,
                directory=True,
            )
        except OSError as error:
            raise self._safe_path_error(operation, target, error) from error

        if expected_root is None:
            self._safe_root_final_path = current_root
            return

        if self._normalize_windows_path(current_root) != self._normalize_windows_path(
            expected_root
        ):
            raise self._safe_path_error(operation, target)

    @staticmethod
    def _safe_path_error(operation: str, target: object, cause=None) -> StdlibError:
        return StdlibError(
            "SONA-FS-005",
            "safe mode rejected a path that changed or escaped the project root",
            operation=operation,
            target=target,
            suggestion="Use a regular file that remains inside the current project root.",
            cause=cause,
        )

    @staticmethod
    def _windows_final_path(path: str | Path, *, directory: bool = False) -> str:
        """Return the canonical path of an open Windows file handle."""
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        create_file = kernel32.CreateFileW
        create_file.argtypes = (
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.LPVOID,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.HANDLE,
        )
        create_file.restype = wintypes.HANDLE
        close_handle = kernel32.CloseHandle
        close_handle.argtypes = (wintypes.HANDLE,)
        close_handle.restype = wintypes.BOOL
        get_final_path = kernel32.GetFinalPathNameByHandleW
        get_final_path.argtypes = (
            wintypes.HANDLE,
            wintypes.LPWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
        )
        get_final_path.restype = wintypes.DWORD

        desired_access = 0x00000080 if directory else 0x80000000  # READ_ATTRIBUTES / GENERIC_READ
        flags = 0x02000000 if directory else 0  # FILE_FLAG_BACKUP_SEMANTICS
        handle = create_file(
            str(path),
            desired_access,
            0x00000001 | 0x00000002 | 0x00000004,  # share read/write/delete
            None,
            3,  # OPEN_EXISTING
            flags,
            None,
        )
        invalid_handle = ctypes.c_void_p(-1).value
        if handle == invalid_handle:
            error = ctypes.get_last_error()
            raise ctypes.WinError(error)
        try:
            required = get_final_path(handle, None, 0, 0)
            if required == 0:
                error = ctypes.get_last_error()
                raise ctypes.WinError(error)
            buffer = ctypes.create_unicode_buffer(required + 1)
            written = get_final_path(handle, buffer, len(buffer), 0)
            if written == 0 or written >= len(buffer):
                error = ctypes.get_last_error()
                raise ctypes.WinError(error)
            return buffer.value
        finally:
            close_handle(handle)

    @staticmethod
    def _normalize_windows_path(path: str) -> str:
        if path.startswith("\\\\?\\UNC\\"):
            path = "\\\\" + path[8:]
        elif path.startswith("\\\\?\\"):
            path = path[4:]
        return ntpath.normpath(path)

    @classmethod
    def _windows_relative_parts(cls, root: str, path: str) -> tuple[str, ...] | None:
        root_parts = PureWindowsPath(cls._normalize_windows_path(root)).parts
        path_parts = PureWindowsPath(cls._normalize_windows_path(path)).parts
        if not root_parts or len(path_parts) < len(root_parts):
            return None
        # Drive letters and UNC server/share names are Windows namespace aliases.
        # Canonical directory components may belong to a case-sensitive filesystem.
        if root_parts[0].casefold() != path_parts[0].casefold():
            return None
        if path_parts[1:len(root_parts)] != root_parts[1:]:
            return None
        return path_parts[len(root_parts):]

    def _project_relative_path(self, target: Path) -> Path:
        if os.name == "nt":
            parts = self._windows_relative_parts(str(self.project_root), str(target))
            if parts is None:
                raise ValueError("path is outside the canonical project root")
            return Path(*parts)
        return target.relative_to(self.project_root)

    def _validate_windows_target(
        self, final_path: str, operation: str, target: object, *, read: bool = True
    ) -> None:
        resolved = self._normalize_windows_path(final_path)
        if self._windows_relative_parts(self._safe_root_final_path, resolved) is None:
            raise self._safe_path_error(operation, target)
        if read and any(_is_secret_name(part) for part in PureWindowsPath(resolved).parts):
            raise StdlibError(
                "SONA-FS-005",
                "safe mode denies secret-file reads",
                operation=operation,
                target=target,
                suggestion="Read non-secret project data or use an approved secret store.",
            )

    def _open_safe_read_windows(self, target: str | Path, operation: str):
        import ctypes
        import msvcrt
        from ctypes import wintypes

        self._ensure_windows_safe_root(operation, target)

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        create_file = kernel32.CreateFileW
        create_file.argtypes = (
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.LPVOID,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.HANDLE,
        )
        create_file.restype = wintypes.HANDLE
        close_handle = kernel32.CloseHandle
        close_handle.argtypes = (wintypes.HANDLE,)
        close_handle.restype = wintypes.BOOL
        handle = create_file(
            str(target),
            0x80000000,  # GENERIC_READ
            0x00000001 | 0x00000002 | 0x00000004,  # share read/write/delete
            None,
            3,  # OPEN_EXISTING
            0,
            None,
        )
        invalid_handle = ctypes.c_void_p(-1).value
        if handle == invalid_handle:
            error = ctypes.get_last_error()
            raise ctypes.WinError(error)
        try:
            final_path = self._windows_final_path_from_handle(handle, kernel32)
            self._validate_windows_target(final_path, operation, target)
            fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | getattr(os, "O_BINARY", 0))
            handle = None  # ownership transferred to the CRT descriptor
            return self._stream_from_fd(fd)
        finally:
            if handle is not None:
                close_handle(handle)

    @staticmethod
    def _windows_final_path_from_handle(handle, kernel32) -> str:
        import ctypes
        from ctypes import wintypes

        get_final_path = kernel32.GetFinalPathNameByHandleW
        get_final_path.argtypes = (
            wintypes.HANDLE,
            wintypes.LPWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
        )
        get_final_path.restype = wintypes.DWORD
        required = get_final_path(handle, None, 0, 0)
        if required == 0:
            error = ctypes.get_last_error()
            raise ctypes.WinError(error)
        buffer = ctypes.create_unicode_buffer(required + 1)
        written = get_final_path(handle, buffer, len(buffer), 0)
        if written == 0 or written >= len(buffer):
            error = ctypes.get_last_error()
            raise ctypes.WinError(error)
        return buffer.value

    def _open_safe_read_posix(self, target: str | Path, operation: str):
        if (
            os.open not in os.supports_dir_fd
            or not hasattr(os, "O_NOFOLLOW")
            or not hasattr(os, "O_DIRECTORY")
        ):
            raise self._safe_path_error(operation, target)
        try:
            relative = self._project_relative_path(Path(target))
        except ValueError as error:
            raise self._safe_path_error(operation, target, error) from error
        parts = relative.parts
        if not parts or any(part in {"", ".", ".."} for part in parts):
            raise self._safe_path_error(operation, target)

        directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        if hasattr(os, "O_CLOEXEC"):
            directory_flags |= os.O_CLOEXEC
        file_flags = os.O_RDONLY | os.O_NOFOLLOW
        if hasattr(os, "O_CLOEXEC"):
            file_flags |= os.O_CLOEXEC

        root_fd = self._open_posix_root(directory_flags, operation, target)
        parent_fd = root_fd
        try:
            for component in parts[:-1]:
                next_fd = os.open(
                    component,
                    directory_flags,
                    dir_fd=parent_fd,
                )
                if parent_fd != root_fd:
                    os.close(parent_fd)
                parent_fd = next_fd
            file_fd = os.open(parts[-1], file_flags, dir_fd=parent_fd)
        except OSError as error:
            if error.errno in {errno.ELOOP, errno.ENOTDIR}:
                raise self._safe_path_error(operation, target, error) from error
            raise
        finally:
            if parent_fd != root_fd:
                os.close(parent_fd)
            os.close(root_fd)
        return self._stream_from_fd(file_fd)

    @staticmethod
    def _stream_from_fd(fd: int, mode: str = "rb"):
        try:
            return os.fdopen(fd, mode)
        except BaseException:
            with suppress(OSError):
                os.close(fd)
            raise

    def _open_posix_root(self, flags: int, operation: str, target: object) -> int:
        opened = []
        try:
            current = os.open(self.project_root.anchor, flags)
            opened.append(current)
            for component in self.project_root.parts[1:]:
                current = os.open(component, flags, dir_fd=current)
                opened.append(current)
            return opened.pop()
        except OSError as error:
            if error.errno in {errno.ELOOP, errno.ENOTDIR}:
                raise self._safe_path_error(operation, target, error) from error
            raise
        finally:
            for fd in reversed(opened):
                os.close(fd)

    def open_read(self, target: str | Path, operation: str):
        """Open a prevalidated file without re-following a raced path."""
        if not self.safe_mode:
            return open(target, "rb")
        if os.name == "nt":
            try:
                return self._open_safe_read_windows(target, operation)
            except StdlibError:
                raise
            except OSError as error:
                if getattr(error, "winerror", None) in {1920, 1921, 4390}:
                    raise self._safe_path_error(operation, target, error) from error
                raise
        return self._open_safe_read_posix(target, operation)

    @contextmanager
    def _windows_safe_path(
        self,
        target: str | Path,
        operation: str,
        *,
        include_final: bool = True,
        create_parents: bool = False,
        read: bool = True,
    ):
        """Pin every Windows path component while a safe operation uses it."""
        import ctypes
        from ctypes import wintypes

        self._ensure_windows_safe_root(operation, target)
        try:
            relative = self._project_relative_path(Path(target))
        except ValueError as error:
            raise self._safe_path_error(operation, target, error) from error

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        create_file = kernel32.CreateFileW
        create_file.argtypes = (
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.LPVOID,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.HANDLE,
        )
        create_file.restype = wintypes.HANDLE
        close_handle = kernel32.CloseHandle
        close_handle.argtypes = (wintypes.HANDLE,)
        close_handle.restype = wintypes.BOOL

        handles = []

        def open_component(path: str):
            handle = create_file(
                path,
                0x00000080,  # FILE_READ_ATTRIBUTES
                0x00000001 | 0x00000002,  # share read/write, not delete
                None,
                3,  # OPEN_EXISTING
                0x02000000,  # FILE_FLAG_BACKUP_SEMANTICS (files and directories)
                None,
            )
            invalid_handle = ctypes.c_void_p(-1).value
            if handle == invalid_handle:
                error = ctypes.get_last_error()
                raise ctypes.WinError(error)
            handles.append(handle)
            return self._windows_final_path_from_handle(handle, kernel32)

        try:
            root_path = open_component(self._safe_root_final_path)
            root = self._normalize_windows_path(self._safe_root_final_path)
            if self._normalize_windows_path(root_path) != root:
                raise self._safe_path_error(operation, target)
            self._validate_windows_target(root_path, operation, target, read=read)
            current = root_path
            pinned_parts = relative.parts if include_final else relative.parts[:-1]
            for component in pinned_parts:
                candidate = ntpath.join(current, component)
                try:
                    current = open_component(candidate)
                except OSError as error:
                    missing = error.errno in {2, 3} or getattr(error, "winerror", None) in {2, 3}
                    if not create_parents or not missing:
                        raise
                    with suppress(FileExistsError):
                        os.mkdir(candidate)
                    current = open_component(candidate)
                self._validate_windows_target(current, operation, target, read=read)
            if not include_final:
                if not relative.parts:
                    raise self._safe_path_error(operation, target)
                current = ntpath.join(current, relative.parts[-1])
            yield current
        except StdlibError:
            raise
        except OSError as error:
            if getattr(error, "winerror", None) in {1920, 1921, 4390}:
                raise self._safe_path_error(operation, target, error) from error
            raise
        finally:
            for handle in reversed(handles):
                close_handle(handle)

    @contextmanager
    def _posix_safe_parent(
        self, target: str | Path, operation: str, *, create_parents: bool = False
    ):
        if (
            os.open not in os.supports_dir_fd
            or not hasattr(os, "O_NOFOLLOW")
            or not hasattr(os, "O_DIRECTORY")
        ):
            raise self._safe_path_error(operation, target)
        try:
            relative = Path(target).relative_to(self.project_root)
        except ValueError as error:
            raise self._safe_path_error(operation, target, error) from error
        parts = relative.parts
        if any(part in {"", ".", ".."} for part in parts):
            raise self._safe_path_error(operation, target)

        directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        if hasattr(os, "O_CLOEXEC"):
            directory_flags |= os.O_CLOEXEC
        root_fd = self._open_posix_root(directory_flags, operation, target)
        parent_fd = root_fd
        try:
            for component in parts[:-1]:
                try:
                    next_fd = os.open(component, directory_flags, dir_fd=parent_fd)
                except FileNotFoundError:
                    if not create_parents:
                        raise
                    with suppress(FileExistsError):
                        os.mkdir(component, dir_fd=parent_fd)
                    next_fd = os.open(component, directory_flags, dir_fd=parent_fd)
                if parent_fd != root_fd:
                    os.close(parent_fd)
                parent_fd = next_fd
            yield parent_fd, (parts[-1] if parts else None)
        except OSError as error:
            if error.errno in {errno.ELOOP, errno.ENOTDIR}:
                raise self._safe_path_error(operation, target, error) from error
            raise
        finally:
            if parent_fd != root_fd:
                os.close(parent_fd)
            os.close(root_fd)

    def safe_create_dir(
        self, target: str | Path, operation: str, *, parents: bool, exist_ok: bool
    ) -> str:
        """Create directories relative to a pinned in-project parent."""
        target = Path(target)
        if os.name == "nt":
            parent = target.parent if target != self.project_root else target
            with self._windows_safe_path(
                parent, operation, create_parents=parents, read=False
            ) as stable_parent:
                if target == self.project_root:
                    if not exist_ok:
                        raise FileExistsError(str(target))
                    return target.as_posix()
                candidate = ntpath.join(stable_parent, target.name)
                try:
                    os.mkdir(candidate)
                except FileExistsError as error:
                    if not exist_ok:
                        raise
                    with self._windows_safe_path(target, operation, read=False) as stable_target:
                        if not Path(stable_target).is_dir():
                            raise FileExistsError(str(target)) from error
                return target.as_posix()

        with self._posix_safe_parent(
            target, operation, create_parents=parents
        ) as (parent_fd, name):
            if name is None:
                if not exist_ok:
                    raise FileExistsError(str(target))
                return target.as_posix()
            try:
                os.mkdir(name, dir_fd=parent_fd)
            except FileExistsError as error:
                if not exist_ok:
                    raise
                info = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
                if stat.S_ISLNK(info.st_mode):
                    raise self._safe_path_error(operation, target) from error
                if not stat.S_ISDIR(info.st_mode):
                    raise
            return target.as_posix()

    def _windows_remove_entry(
        self,
        candidate: str,
        operation: str,
        original_target: object,
        *,
        recursive: bool,
    ) -> bool:
        """Remove an in-root Windows entry through the handle opened for that entry."""
        import ctypes
        from ctypes import wintypes

        class AttributeTagInfo(ctypes.Structure):
            _fields_ = [("attributes", wintypes.DWORD), ("tag", wintypes.DWORD)]

        class FileDispositionInfo(ctypes.Structure):
            _fields_ = [("delete_file", wintypes.BOOLEAN)]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        create_file = kernel32.CreateFileW
        create_file.argtypes = (
            wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
            wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
        )
        create_file.restype = wintypes.HANDLE
        close_handle = kernel32.CloseHandle
        close_handle.argtypes = (wintypes.HANDLE,)
        close_handle.restype = wintypes.BOOL
        get_info = kernel32.GetFileInformationByHandleEx
        get_info.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD)
        get_info.restype = wintypes.BOOL
        set_info = kernel32.SetFileInformationByHandle
        set_info.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD)
        set_info.restype = wintypes.BOOL

        handle = create_file(
            candidate,
            0x00010000 | 0x00000080,  # DELETE | FILE_READ_ATTRIBUTES
            0x1 | 0x2,  # share read/write, not delete
            None,
            3,  # OPEN_EXISTING
            0x02000000 | 0x00200000,  # BACKUP_SEMANTICS | OPEN_REPARSE_POINT
            None,
        )
        if handle == ctypes.c_void_p(-1).value:
            error = ctypes.get_last_error()
            if error in {2, 3}:
                return False
            raise ctypes.WinError(error)
        try:
            final_path = self._windows_final_path_from_handle(handle, kernel32)
            self._validate_windows_target(final_path, operation, original_target, read=False)
            info = AttributeTagInfo()
            if not get_info(handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
                raise ctypes.WinError(ctypes.get_last_error())

            is_reparse = bool(info.attributes & 0x400)
            is_directory = bool(info.attributes & 0x10)
            if is_directory and not is_reparse and recursive:
                with os.scandir(final_path) as entries:
                    children = [entry.name for entry in entries]
                for name in children:
                    self._windows_remove_entry(
                        ntpath.join(final_path, name),
                        operation,
                        original_target,
                        recursive=True,
                    )
            elif is_directory and not is_reparse:
                with os.scandir(final_path) as entries:
                    if next(entries, None) is not None:
                        raise OSError(errno.ENOTEMPTY, os.strerror(errno.ENOTEMPTY), candidate)

            disposition = FileDispositionInfo(True)
            if not set_info(handle, 4, ctypes.byref(disposition), ctypes.sizeof(disposition)):
                raise ctypes.WinError(ctypes.get_last_error())
            return True
        finally:
            close_handle(handle)

    def safe_remove(self, target: str | Path, operation: str, *, recursive: bool) -> bool:
        """Remove an in-project entry without resolving a replaceable parent path."""
        self.require("filesystem_write", operation, target)
        target = Path(target)
        if target == self.project_root:
            raise self._safe_path_error(operation, target)

        if os.name == "nt":
            with self._windows_safe_path(
                target.parent, operation, read=False
            ) as stable_parent:
                return self._windows_remove_entry(
                    ntpath.join(stable_parent, target.name),
                    operation,
                    target,
                    recursive=recursive,
                )

        with self._posix_safe_parent(target, operation) as (parent_fd, name):
            if name is None:
                raise self._safe_path_error(operation, target)
            try:
                info = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
            except FileNotFoundError:
                return False
            if stat.S_ISDIR(info.st_mode):
                if recursive:
                    if not shutil.rmtree.avoids_symlink_attacks:
                        raise self._safe_path_error(operation, target)
                    shutil.rmtree(name, dir_fd=parent_fd)
                else:
                    os.rmdir(name, dir_fd=parent_fd)
            else:
                os.unlink(name, dir_fd=parent_fd)
            return True

    def safe_rename(self, source: str | Path, target: str | Path, operation: str) -> str:
        """Rename an entry while both parent directories remain pinned in-root."""
        self.require("filesystem_write", operation, source)
        self.require("filesystem_write", operation, target)
        source = Path(source)
        target = Path(target)
        if source == self.project_root or target == self.project_root:
            raise self._safe_path_error(operation, target)
        if os.name == "nt":
            with (
                self._windows_safe_path(
                    source.parent, operation, read=False
                ) as stable_source_parent,
                self._windows_safe_path(
                    target.parent, operation, read=False
                ) as stable_target_parent,
            ):
                os.rename(
                    ntpath.join(stable_source_parent, source.name),
                    ntpath.join(stable_target_parent, target.name),
                )
            return target.as_posix()

        with (
            self._posix_safe_parent(source, operation) as (source_parent_fd, source_name),
            self._posix_safe_parent(target, operation) as (target_parent_fd, target_name),
        ):
            if source_name is None or target_name is None:
                raise self._safe_path_error(operation, target)
            os.rename(
                source_name,
                target_name,
                src_dir_fd=source_parent_fd,
                dst_dir_fd=target_parent_fd,
            )
        return target.as_posix()

    def safe_move(
        self, source: str | Path, target: str | Path, operation: str, *, overwrite: bool
    ) -> str:
        """Move an entry with confined overwrite and cross-device fallback."""
        source = Path(source)
        target = Path(target)
        if source == target or source in target.parents or target in source.parents:
            raise ValueError("move destination overlaps source")
        source_info = self.safe_stat(source, operation)
        if source_info is None:
            raise FileNotFoundError(str(source))
        target_info = self.safe_stat(target, operation)
        if target_info is not None:
            if not overwrite:
                raise FileExistsError(str(target))
            self.safe_remove(target, operation, recursive=True)
        try:
            return self.safe_rename(source, target, operation)
        except OSError as error:
            if error.errno != errno.EXDEV:
                raise
        self.safe_copy(source, target, operation, overwrite=False)
        self.safe_remove(source, operation, recursive=True)
        return target.as_posix()

    def safe_touch(self, target: str | Path, operation: str, *, exist_ok: bool) -> str:
        self.require("filesystem_write", operation, target)
        target = Path(target)
        info = self.safe_stat(target, operation)
        if info is not None and not exist_ok:
            raise FileExistsError(str(target))
        with self.open_write(
            target, operation, append=True, create_parents=True
        ) as stream:
            if os.name == "nt":
                now = time.time()
                self._set_windows_times_from_fd(stream.fileno(), now, now)
            else:
                os.utime(stream.fileno(), None)
        return str(target)

    @staticmethod
    def _set_windows_times_from_fd(fd: int, access_time, modified_time) -> None:
        import ctypes
        import msvcrt
        from ctypes import wintypes

        class FileTime(ctypes.Structure):
            _fields_ = [("low", wintypes.DWORD), ("high", wintypes.DWORD)]

        def to_filetime(timestamp: float) -> FileTime:
            ticks = int((timestamp + 11644473600) * 10_000_000)
            return FileTime(ticks & 0xFFFFFFFF, ticks >> 32)

        access = to_filetime(access_time) if access_time is not None else None
        modified = to_filetime(modified_time) if modified_time is not None else None
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        set_file_time = kernel32.SetFileTime
        set_file_time.argtypes = (
            wintypes.HANDLE,
            ctypes.POINTER(FileTime),
            ctypes.POINTER(FileTime),
            ctypes.POINTER(FileTime),
        )
        set_file_time.restype = wintypes.BOOL
        access_pointer = ctypes.byref(access) if access is not None else None
        modified_pointer = ctypes.byref(modified) if modified is not None else None
        if not set_file_time(
            wintypes.HANDLE(msvcrt.get_osfhandle(fd)),
            None,
            access_pointer,
            modified_pointer,
        ):
            raise ctypes.WinError(ctypes.get_last_error())

    def _windows_mutation_handle(self, candidate: str, operation: str, target: object):
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        create_file = kernel32.CreateFileW
        create_file.argtypes = (
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.LPVOID,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.HANDLE,
        )
        create_file.restype = wintypes.HANDLE
        handle = create_file(
            candidate,
            0x00000100 | 0x00000080,  # FILE_WRITE_ATTRIBUTES | FILE_READ_ATTRIBUTES
            0x1 | 0x2,
            None,
            3,
            0x02000000 | 0x00200000,  # BACKUP_SEMANTICS | OPEN_REPARSE_POINT
            None,
        )
        if handle == ctypes.c_void_p(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            final_path = StdlibRuntimeContext._windows_final_path_from_handle(handle, kernel32)
            # Mutation must not follow a final link, even when its target remains in-root.
            info = StdlibRuntimeContext._windows_handle_attributes(handle, kernel32)
            if info & 0x400:
                raise StdlibRuntimeContext._safe_path_error(operation, target)
            self._validate_windows_target(final_path, operation, target, read=False)
            return kernel32, handle
        except BaseException:
            kernel32.CloseHandle(handle)
            raise

    def safe_chmod(self, target: str | Path, mode: int | str, operation: str) -> bool:
        self.require("filesystem_write", operation, target)
        try:
            value = int(mode, 8) if isinstance(mode, str) else int(mode)
        except (TypeError, ValueError):
            return False
        target = Path(target)
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            with self._windows_safe_path(target.parent, operation, read=False) as stable_parent:
                kernel32, handle = self._windows_mutation_handle(
                    ntpath.join(stable_parent, target.name), operation, target
                )
                try:
                    class FileBasicInfo(ctypes.Structure):
                        _fields_ = [
                            ("creation_time", ctypes.c_longlong),
                            ("last_access_time", ctypes.c_longlong),
                            ("last_write_time", ctypes.c_longlong),
                            ("change_time", ctypes.c_longlong),
                            ("file_attributes", wintypes.DWORD),
                        ]
                    current = self._windows_handle_attributes(handle, kernel32)
                    readonly = not bool(value & 0o222)
                    attributes = (current | 0x1) if readonly else (current & ~0x1)
                    if attributes == 0:
                        attributes = 0x80
                    info = FileBasicInfo(0, 0, 0, 0, attributes)
                    set_info = kernel32.SetFileInformationByHandle
                    set_info.argtypes = (
                        wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD
                    )
                    set_info.restype = wintypes.BOOL
                    if not set_info(handle, 0, ctypes.byref(info), ctypes.sizeof(info)):
                        raise ctypes.WinError(ctypes.get_last_error())
                    return True
                finally:
                    kernel32.CloseHandle(handle)

        with self._posix_safe_parent(target, operation) as (parent_fd, name):
            if name is None:
                raise self._safe_path_error(operation, target)
            try:
                info = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
            except FileNotFoundError:
                return False
            if stat.S_ISLNK(info.st_mode):
                raise self._safe_path_error(operation, target)
            try:
                os.chmod(name, value, dir_fd=parent_fd, follow_symlinks=False)
                return True
            except (NotImplementedError, OSError):
                return False

    def safe_set_times(
        self,
        target: str | Path,
        operation: str,
        *,
        access_time: float | None,
        modified_time: float | None,
    ) -> bool:
        self.require("filesystem_write", operation, target)
        target = Path(target)
        if access_time is None and modified_time is None:
            now = time.time()
            times = (now, now)
        else:
            now = time.time()
            times = (
                access_time if access_time is not None else now,
                modified_time if modified_time is not None else now,
            )

        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            with self._windows_safe_path(target.parent, operation, read=False) as stable_parent:
                kernel32, handle = self._windows_mutation_handle(
                    ntpath.join(stable_parent, target.name), operation, target
                )
                try:
                    def to_filetime(timestamp):
                        if timestamp is None:
                            return None
                        ticks = int((timestamp + 11644473600) * 10_000_000)
                        return FileTime(ticks & 0xFFFFFFFF, ticks >> 32)

                    class FileTime(ctypes.Structure):
                        _fields_ = [("low", wintypes.DWORD), ("high", wintypes.DWORD)]

                    atime_value, mtime_value = times
                    atime = to_filetime(atime_value)
                    mtime = to_filetime(mtime_value)
                    set_file_time = kernel32.SetFileTime
                    set_file_time.argtypes = (
                        wintypes.HANDLE,
                        ctypes.POINTER(FileTime),
                        ctypes.POINTER(FileTime),
                        ctypes.POINTER(FileTime),
                    )
                    set_file_time.restype = wintypes.BOOL
                    atime_pointer = ctypes.byref(atime) if atime else None
                    mtime_pointer = ctypes.byref(mtime) if mtime else None
                    if not set_file_time(handle, None, atime_pointer, mtime_pointer):
                        raise ctypes.WinError(ctypes.get_last_error())
                    return True
                finally:
                    kernel32.CloseHandle(handle)

        with self._posix_safe_parent(target, operation) as (parent_fd, name):
            if name is None:
                raise self._safe_path_error(operation, target)
            try:
                info = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
            except FileNotFoundError:
                return False
            if stat.S_ISLNK(info.st_mode):
                raise self._safe_path_error(operation, target)
            try:
                os.utime(name, times=times, dir_fd=parent_fd, follow_symlinks=False)
                return True
            except OSError:
                return False

    def safe_symlink(
        self, link_target: str, link_path: str | Path, operation: str, *, exist_ok: bool
    ) -> bool:
        self.require("filesystem_write", operation, link_path)
        link_path = Path(link_path)
        if exist_ok:
            self.safe_remove(link_path, operation, recursive=True)
        if os.name == "nt":
            with self._windows_safe_path(link_path.parent, operation, read=False) as stable_parent:
                candidate = ntpath.join(stable_parent, link_path.name)
                try:
                    os.symlink(link_target, candidate)
                    return True
                except (OSError, NotImplementedError):
                    return False
        with self._posix_safe_parent(link_path, operation) as (parent_fd, name):
            if name is None:
                raise self._safe_path_error(operation, link_path)
            try:
                os.symlink(link_target, name, dir_fd=parent_fd)
                return True
            except (OSError, NotImplementedError):
                return False

    @staticmethod
    def _windows_handle_attributes(handle, kernel32) -> int:
        import ctypes
        from ctypes import wintypes

        class AttributeTagInfo(ctypes.Structure):
            _fields_ = [("attributes", wintypes.DWORD), ("tag", wintypes.DWORD)]

        get_info = kernel32.GetFileInformationByHandleEx
        get_info.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD)
        get_info.restype = wintypes.BOOL
        info = AttributeTagInfo()
        if not get_info(handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
            raise ctypes.WinError(ctypes.get_last_error())
        return int(info.attributes)

    def safe_copy(
        self,
        source: str | Path,
        target: str | Path,
        operation: str,
        *,
        overwrite: bool,
    ) -> str:
        """Copy files and trees using the same safe open paths as direct IO."""
        self.require("filesystem_read", operation, source)
        self.require("filesystem_write", operation, target)
        source = Path(source)
        target = Path(target)
        source_info = self.safe_stat(source, operation)
        if source_info is None:
            raise FileNotFoundError(str(source))

        if stat.S_ISDIR(source_info.st_mode):
            if source == target or source in target.parents or target in source.parents:
                raise ValueError("copy destination overlaps source")
            target_info = self.safe_stat(target, operation)
            if target_info is not None:
                if not overwrite:
                    raise FileExistsError(str(target))
                self.safe_remove(target, operation, recursive=True)
            self.safe_create_dir(
                target, operation, parents=True, exist_ok=False
            )
            visited: set[str] = set()

            def copy_directory(src_dir: Path, dst_dir: Path, directory_info) -> None:
                if os.name == "nt":
                    with self._windows_safe_path(src_dir, operation) as stable:
                        identity = self._normalize_windows_path(stable).casefold()
                else:
                    identity = os.path.normcase(os.path.realpath(src_dir))
                if identity in visited:
                    return
                visited.add(identity)
                for name in self.safe_list_dir(src_dir, operation):
                    child_source = src_dir / name
                    child_target = dst_dir / name
                    info = self.safe_stat(child_source, operation)
                    if info is None:
                        raise FileNotFoundError(str(child_source))
                    if stat.S_ISDIR(info.st_mode):
                        self.safe_create_dir(
                            child_target, operation, parents=True, exist_ok=False
                        )
                        copy_directory(child_source, child_target, info)
                    elif stat.S_ISREG(info.st_mode):
                        self._safe_copy_file(
                            child_source, child_target, operation, overwrite=False
                        )
                    else:
                        raise self._safe_path_error(operation, child_source)
                self._safe_apply_directory_metadata(
                    dst_dir, directory_info, operation
                )

            copy_directory(source, target, source_info)
            return target.as_posix()

        if not stat.S_ISREG(source_info.st_mode):
            raise self._safe_path_error(operation, source)
        target_info = self.safe_stat(target, operation)
        if target_info is not None and stat.S_ISDIR(target_info.st_mode):
            target = target / source.name
            target_info = self.safe_stat(target, operation)
        if target_info is not None and (
            source == target
            or (source_info.st_dev, source_info.st_ino)
            == (target_info.st_dev, target_info.st_ino)
        ):
            raise shutil.SameFileError(str(source), str(target), "same file")
        if target_info is not None and not overwrite:
            raise FileExistsError(str(target))

        self._safe_copy_file(source, target, operation, overwrite=overwrite)
        return target.as_posix()

    def _safe_copy_file(
        self, source: Path, target: Path, operation: str, *, overwrite: bool
    ) -> None:
        with self.open_read(source, operation) as source_stream:
            source_info = os.fstat(source_stream.fileno())
            with self.open_write(
                target,
                operation,
                exclusive=not overwrite,
            ) as target_stream:
                shutil.copyfileobj(source_stream, target_stream)
                target_stream.flush()
                self._safe_apply_copy_metadata(
                    target_stream.fileno(), source_info
                )

    @staticmethod
    def _safe_apply_copy_metadata(fd: int, source_info) -> None:
        if os.name != "nt":
            with suppress(OSError, NotImplementedError):
                os.fchmod(fd, stat.S_IMODE(source_info.st_mode))
            with suppress(OSError, NotImplementedError):
                os.utime(
                    fd,
                    ns=(source_info.st_atime_ns, source_info.st_mtime_ns),
                )
            return

        import ctypes
        import msvcrt
        from ctypes import wintypes

        class FileTime(ctypes.Structure):
            _fields_ = [("low", wintypes.DWORD), ("high", wintypes.DWORD)]

        def to_filetime(timestamp: float) -> FileTime:
            ticks = int((timestamp + 11644473600) * 10_000_000)
            return FileTime(ticks & 0xFFFFFFFF, ticks >> 32)

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        set_file_time = kernel32.SetFileTime
        set_file_time.argtypes = (
            wintypes.HANDLE, ctypes.POINTER(FileTime), ctypes.POINTER(FileTime),
            ctypes.POINTER(FileTime),
        )
        set_file_time.restype = wintypes.BOOL
        handle = wintypes.HANDLE(msvcrt.get_osfhandle(fd))
        access = to_filetime(source_info.st_atime)
        modified = to_filetime(source_info.st_mtime)
        if not set_file_time(handle, None, ctypes.byref(access), ctypes.byref(modified)):
            raise ctypes.WinError(ctypes.get_last_error())
        class FileBasicInfo(ctypes.Structure):
            _fields_ = [
                ("creation_time", ctypes.c_longlong),
                ("last_access_time", ctypes.c_longlong),
                ("last_write_time", ctypes.c_longlong),
                ("change_time", ctypes.c_longlong),
                ("file_attributes", wintypes.DWORD),
            ]

        get_info = kernel32.GetFileInformationByHandleEx
        get_info.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD)
        get_info.restype = wintypes.BOOL
        current = FileBasicInfo()
        if not get_info(handle, 0, ctypes.byref(current), ctypes.sizeof(current)):
            raise ctypes.WinError(ctypes.get_last_error())
        readonly = not bool(source_info.st_mode & 0o222)
        attributes = (
            current.file_attributes | 0x1
            if readonly
            else current.file_attributes & ~0x1
        )
        if attributes == 0:
            attributes = 0x80
        copied = FileBasicInfo(0, 0, 0, 0, attributes)
        set_info = kernel32.SetFileInformationByHandle
        set_info.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD)
        set_info.restype = wintypes.BOOL
        if not set_info(handle, 0, ctypes.byref(copied), ctypes.sizeof(copied)):
            raise ctypes.WinError(ctypes.get_last_error())

    def _safe_apply_directory_metadata(
        self, target: Path, source_info, operation: str
    ) -> None:
        if os.name == "nt":
            import ctypes
            import msvcrt
            from ctypes import wintypes

            with self._windows_safe_path(target, operation, read=False) as stable:
                kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
                create_file = kernel32.CreateFileW
                create_file.argtypes = (
                    wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                    wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
                )
                create_file.restype = wintypes.HANDLE
                handle = create_file(
                    stable,
                    0x00000100 | 0x00000080,  # FILE_WRITE_ATTRIBUTES | READ_ATTRIBUTES
                    0x1 | 0x2,
                    None,
                    3,
                    0x02000000 | 0x00200000,
                    None,
                )
                if handle == ctypes.c_void_p(-1).value:
                    raise ctypes.WinError(ctypes.get_last_error())
                try:
                    final_path = self._windows_final_path_from_handle(handle, kernel32)
                    self._validate_windows_target(final_path, operation, target, read=False)
                    fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | getattr(os, "O_BINARY", 0))
                    handle = None
                    try:
                        self._safe_apply_copy_metadata(fd, source_info)
                    finally:
                        os.close(fd)
                finally:
                    if handle is not None:
                        kernel32.CloseHandle(handle)
            return

        with self._posix_safe_parent(target, operation) as (parent_fd, name):
            if name is None:
                fd = os.dup(parent_fd)
            else:
                flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
                flags |= getattr(os, "O_CLOEXEC", 0)
                fd = os.open(name, flags, dir_fd=parent_fd)
            try:
                self._safe_apply_copy_metadata(fd, source_info)
            finally:
                os.close(fd)

    def _windows_write_stream(
        self, candidate: str, operation: str, *, append: bool, exclusive: bool = False
    ):
        import ctypes
        import msvcrt
        from ctypes import wintypes

        class AttributeTagInfo(ctypes.Structure):
            _fields_ = [("attributes", wintypes.DWORD), ("tag", wintypes.DWORD)]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        create_file = kernel32.CreateFileW
        create_file.argtypes = (
            wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
            wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
        )
        create_file.restype = wintypes.HANDLE
        close_handle = kernel32.CloseHandle
        close_handle.argtypes = (wintypes.HANDLE,)
        close_handle.restype = wintypes.BOOL
        get_info = kernel32.GetFileInformationByHandleEx
        get_info.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD)
        get_info.restype = wintypes.BOOL
        handle = create_file(
            candidate,
            0x40000000 | 0x80,  # GENERIC_WRITE | FILE_READ_ATTRIBUTES
            0x1 | 0x2,  # share read/write, not delete
            None,
            1 if exclusive else 4,  # CREATE_NEW or OPEN_ALWAYS; validate before truncating
            0x00200000,  # FILE_FLAG_OPEN_REPARSE_POINT
            None,
        )
        if handle == ctypes.c_void_p(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            info = AttributeTagInfo()
            if not get_info(handle, 9, ctypes.byref(info), ctypes.sizeof(info)):
                raise ctypes.WinError(ctypes.get_last_error())
            if info.attributes & 0x400:  # FILE_ATTRIBUTE_REPARSE_POINT
                raise self._safe_path_error(operation, candidate)
            final_path = self._windows_final_path_from_handle(handle, kernel32)
            self._validate_windows_target(final_path, operation, candidate, read=False)
            flags = os.O_WRONLY | os.O_BINARY | (os.O_APPEND if append else 0)
            fd = msvcrt.open_osfhandle(handle, flags)
            handle = None
            try:
                if not append:
                    os.ftruncate(fd, 0)
                return self._stream_from_fd(fd, "ab" if append else "wb")
            except BaseException:
                with suppress(OSError):
                    os.close(fd)
                raise
        finally:
            if handle is not None:
                close_handle(handle)

    @contextmanager
    def open_write(
        self,
        target: str | Path,
        operation: str,
        *,
        append: bool = False,
        exclusive: bool = False,
        create_parents: bool | None = None,
    ):
        """Open a granted write through a pinned parent without following a final link."""
        self.require("filesystem_write", operation, target)
        target = Path(target)
        if create_parents is None:
            create_parents = not append
        if os.name == "nt":
            with self._windows_safe_path(
                target.parent, operation, create_parents=create_parents, read=False
            ) as stable_parent:
                candidate = ntpath.join(stable_parent, target.name)
                with self._windows_write_stream(
                    candidate, operation, append=append, exclusive=exclusive
                ) as stream:
                    yield stream
            return
        with self._posix_safe_parent(
            target, operation, create_parents=create_parents
        ) as (parent_fd, name):
            if name is None:
                raise IsADirectoryError(str(target))
            flags = os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW
            flags |= os.O_APPEND if append else os.O_TRUNC
            if exclusive:
                flags |= os.O_EXCL
            flags |= getattr(os, "O_CLOEXEC", 0)
            try:
                fd = os.open(name, flags, 0o666, dir_fd=parent_fd)
            except OSError as error:
                if error.errno in {errno.ELOOP, errno.ENOTDIR}:
                    raise self._safe_path_error(operation, target, error) from error
                raise
            with self._stream_from_fd(fd, "ab" if append else "wb") as stream:
                yield stream

    def safe_stat(self, target: str | Path, operation: str):
        """Return metadata for an in-root object without following raced links."""
        if not self.safe_mode:
            return Path(target).stat()
        if os.name == "nt":
            try:
                with self._windows_safe_path(target, operation) as stable_path:
                    return Path(stable_path).stat()
            except OSError as error:
                if error.errno in {errno.ENOENT, errno.ENOTDIR} or getattr(
                    error,
                    "winerror",
                    None,
                ) in {2, 3}:
                    return None
                raise
        try:
            with self._posix_safe_parent(target, operation) as (parent_fd, name):
                if name is None:
                    return os.fstat(parent_fd)
                try:
                    info = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
                except FileNotFoundError:
                    return None
                if stat.S_ISLNK(info.st_mode):
                    raise self._safe_path_error(operation, target)
                return info
        except FileNotFoundError:
            return None

    def safe_list_dir(
        self,
        target: str | Path,
        operation: str,
        *,
        recursive: bool = False,
    ) -> list[str]:
        """List entries through a pinned, in-root directory handle."""
        if not self.safe_mode:
            from . import fs

            return fs.list_dir(str(target), recursive=recursive)
        if os.name == "nt":
            pending = [(Path(target), "")]
            visited = set()
            results: list[str] = []
            while pending:
                directory, prefix = pending.pop()
                with self._windows_safe_path(directory, operation) as stable_path:
                    identity = self._normalize_windows_path(stable_path)
                    if identity in visited:
                        continue
                    visited.add(identity)
                    with os.scandir(stable_path) as entries:
                        for entry in entries:
                            relative = f"{prefix}/{entry.name}" if prefix else entry.name
                            results.append(relative)
                            if not recursive or _is_secret_name(entry.name):
                                continue
                            try:
                                info = entry.stat(follow_symlinks=False)
                            except FileNotFoundError:
                                continue
                            reparse = getattr(info, "st_file_attributes", 0) & 0x400
                            if stat.S_ISDIR(info.st_mode) and not reparse:
                                pending.append((directory / entry.name, relative))
            return sorted(results)

        with self._posix_safe_parent(target, operation) as (parent_fd, name):
            directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
            if hasattr(os, "O_CLOEXEC"):
                directory_flags |= os.O_CLOEXEC
            if name is None:
                root_fd = os.dup(parent_fd)
            else:
                try:
                    root_fd = os.open(name, directory_flags, dir_fd=parent_fd)
                except OSError as error:
                    if error.errno in {errno.ELOOP, errno.ENOTDIR}:
                        raise self._safe_path_error(operation, target, error) from error
                    raise

        def walk(directory_fd: int, prefix: str, output: list[str]) -> None:
            names = os.listdir(directory_fd)
            for entry in names:
                relative = f"{prefix}/{entry}" if prefix else entry
                output.append(relative)
                if _is_secret_name(entry):
                    continue
                try:
                    info = os.stat(entry, dir_fd=directory_fd, follow_symlinks=False)
                except FileNotFoundError:
                    continue
                if stat.S_ISDIR(info.st_mode):
                    try:
                        child_fd = os.open(entry, directory_flags, dir_fd=directory_fd)
                    except FileNotFoundError:
                        continue
                    except OSError as error:
                        if error.errno in {errno.ELOOP, errno.ENOTDIR}:
                            continue
                        raise
                    try:
                        walk(child_fd, relative, output)
                    finally:
                        os.close(child_fd)

        try:
            if not recursive:
                return sorted(os.listdir(root_fd))
            results: list[str] = []
            walk(root_fd, "", results)
            return sorted(results)
        finally:
            os.close(root_fd)

    def safe_readlink(self, target: str | Path, operation: str):
        """Read a link target without resolving a replaceable parent path."""
        if not self.safe_mode:
            return os.readlink(target)
        if os.name == "nt":
            with self._windows_safe_path(
                target,
                operation,
                include_final=False,
            ) as stable_path:
                try:
                    return os.readlink(stable_path)
                except OSError:
                    return None
        with self._posix_safe_parent(target, operation) as (parent_fd, name):
            if name is None:
                raise self._safe_path_error(operation, target)
            try:
                return os.readlink(name, dir_fd=parent_fd)
            except OSError:
                return None

    def require(self, capability: str, operation: str, target: object = "") -> None:
        if bool(getattr(self.capabilities, capability, False)):
            return
        family = "SONA-HTTP-005" if capability == "network" else "SONA-FS-005"
        if capability.startswith("console"):
            family = "SONA-IO-003"
        raise StdlibError(
            family,
            f"runtime capability '{capability}' is disabled",
            operation=operation,
            target=target,
            suggestion="Run without safe mode or grant the explicit runtime capability.",
            is_url=capability == "network",
        )

    def resolve_path(
        self,
        value: object,
        *,
        write: bool,
        operation: str,
        follow_final_symlink: bool = True,
    ) -> Path:
        capability = "filesystem_write" if write else "filesystem_read"
        self.require(capability, operation, value)
        if not isinstance(value, (str, Path)) or "\x00" in str(value):
            raise StdlibError(
                "SONA-FS-001",
                "filesystem path is invalid",
                operation=operation,
                target=value,
                suggestion="Pass a non-empty path without null characters.",
            )
        candidate = Path(value)
        if not self.safe_mode:
            return candidate
        if not follow_final_symlink:
            entry = candidate if candidate.is_absolute() else self.project_root / candidate
            resolved_parent = entry.parent.resolve()
            try:
                self._project_relative_path(resolved_parent)
            except ValueError as error:
                raise StdlibError(
                    "SONA-FS-005",
                    "safe-mode path escapes the project root",
                    operation=operation,
                    target=value,
                    suggestion="Use a path inside the current project root.",
                    cause=error,
                ) from error
            entry = resolved_parent / entry.name
            if entry.is_symlink():
                return entry
        resolved = (
            candidate.resolve()
            if candidate.is_absolute()
            else (self.project_root / candidate).resolve()
        )
        try:
            self._project_relative_path(resolved)
        except ValueError as error:
            raise StdlibError(
                "SONA-FS-005",
                "safe-mode path escapes the project root",
                operation=operation,
                target=value,
                suggestion="Use a path inside the current project root.",
                cause=error,
            ) from error
        if not write and any(_is_secret_name(part) for part in resolved.parts):
            raise StdlibError(
                "SONA-FS-005",
                "safe mode denies secret-file reads",
                operation=operation,
                target=value,
                suggestion="Read non-secret project data or run through an approved secret store.",
            )
        return resolved
