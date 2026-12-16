"""Native glue exposing :mod:`sona.stdlib.fs` to the Sona runtime."""

from __future__ import annotations

import io
import stat
import time
from pathlib import Path
from typing import Optional

from . import fs as _fs
from .errors import StdlibError, raise_fs_error
from .runtime_context import StdlibRuntimeContext

_SONA_PRIVATE_GLOBALS_MARKER = _fs._SONA_PRIVATE_GLOBALS_MARKER


def _utf8(encoding: str | None, operation: str, target: object) -> str:
    value = (encoding or "utf-8").lower().replace("_", "-")
    if value not in {"utf-8", "utf8"}:
        raise StdlibError(
            "SONA-FS-006",
            "canonical text operations require UTF-8",
            operation=operation,
            target=target,
            suggestion="Use encoding='utf-8'.",
        )
    return "utf-8"


class _BoundFilesystem:
    def __init__(self, interpreter) -> None:
        self.context = StdlibRuntimeContext(interpreter)

    def _path(self, value, *, write: bool, operation: str):
        return self.context.resolve_path(value, write=write, operation=operation)

    def fs_read_text(self, path, encoding="utf-8"):
        try:
            target = self._path(path, write=False, operation="fs.read_text")
            normalized_encoding = _utf8(encoding, "fs.read_text", path)
            if self.context.safe_mode:
                with self.context.open_read(target, "fs.read_text") as handle:
                    payload = handle.read()
                return io.TextIOWrapper(
                    io.BytesIO(payload),
                    encoding=normalized_encoding,
                    newline=None,
                ).read()
            return _fs.read_text(str(target), normalized_encoding)
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.read_text", path, error)

    def fs_read_bytes(self, path):
        try:
            target = self._path(path, write=False, operation="fs.read_bytes")
            if self.context.safe_mode:
                with self.context.open_read(target, "fs.read_bytes") as handle:
                    return handle.read()
            return _fs.read_bytes(str(target))
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.read_bytes", path, error)

    def fs_write_text(self, path, content, encoding="utf-8"):
        try:
            target = self._path(path, write=True, operation="fs.write_text")
            if self.context.safe_mode:
                normalized_encoding = _utf8(encoding, "fs.write_text", path)
                with self.context.open_write(target, "fs.write_text") as stream:
                    with io.TextIOWrapper(stream, encoding=normalized_encoding) as writer:
                        return writer.write(str(content))
            return _fs.write_text(str(target), str(content), _utf8(encoding, "fs.write_text", path))
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.write_text", path, error)

    def fs_write_bytes(self, path, data):
        try:
            target = self._path(path, write=True, operation="fs.write_bytes")
            if self.context.safe_mode:
                with self.context.open_write(target, "fs.write_bytes") as stream:
                    return stream.write(data)
            return _fs.write_bytes(str(target), data)
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.write_bytes", path, error)

    def fs_append_text(self, path, content, encoding="utf-8"):
        try:
            target = self._path(path, write=True, operation="fs.append_text")
            if self.context.safe_mode:
                normalized_encoding = _utf8(encoding, "fs.append_text", path)
                with self.context.open_write(target, "fs.append_text", append=True) as stream:
                    with io.TextIOWrapper(stream, encoding=normalized_encoding) as writer:
                        return writer.write(str(content))
            return _fs.append_text(str(target), str(content), _utf8(encoding, "fs.append_text", path))
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.append_text", path, error)

    def fs_exists(self, path):
        try:
            target = self._path(path, write=False, operation="fs.exists")
            if self.context.safe_mode:
                return self.context.safe_stat(target, "fs.exists") is not None
            return _fs.exists(str(target))
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.exists", path, error)

    def fs_is_file(self, path):
        try:
            target = self._path(path, write=False, operation="fs.is_file")
            if self.context.safe_mode:
                info = self.context.safe_stat(target, "fs.is_file")
                return info is not None and stat.S_ISREG(info.st_mode)
            return _fs.is_file(str(target))
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.is_file", path, error)

    def fs_is_dir(self, path):
        try:
            target = self._path(path, write=False, operation="fs.is_dir")
            if self.context.safe_mode:
                info = self.context.safe_stat(target, "fs.is_dir")
                return info is not None and stat.S_ISDIR(info.st_mode)
            return _fs.is_dir(str(target))
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.is_dir", path, error)

    def fs_list_dir(self, path, recursive=False):
        try:
            target = self._path(path, write=False, operation="fs.list_dir")
            if self.context.safe_mode:
                return self.context.safe_list_dir(
                    target,
                    "fs.list_dir",
                    recursive=bool(recursive),
                )
            return _fs.list_dir(str(target), recursive=bool(recursive))
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.list_dir", path, error)

    def fs_create_dir(self, path, parents=True, exist_ok=True):
        try:
            target = self._path(path, write=True, operation="fs.create_dir")
            if self.context.safe_mode:
                return self.context.safe_create_dir(
                    target, "fs.create_dir", parents=bool(parents), exist_ok=bool(exist_ok)
                )
            return _fs.create_dir(str(target), parents=bool(parents), exist_ok=bool(exist_ok))
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.create_dir", path, error)

    def fs_remove(self, path, recursive=True):
        try:
            target = self.context.resolve_path(
                path,
                write=True,
                operation="fs.remove",
                follow_final_symlink=False,
            )
            if self.context.safe_mode:
                return self.context.safe_remove(
                    target, "fs.remove", recursive=bool(recursive)
                )
            return _fs.remove(str(target), recursive=bool(recursive))
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.remove", path, error)

    def fs_rename(self, source, destination):
        try:
            src = self._path(source, write=True, operation="fs.rename")
            dst = self._path(destination, write=True, operation="fs.rename")
            if self.context.safe_mode:
                return self.context.safe_rename(src, dst, "fs.rename")
            return Path(_fs.rename(str(src), str(dst))).as_posix()
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.rename", source, error)

    def fs_copy(self, source, destination, overwrite=True):
        try:
            src = self._path(source, write=False, operation="fs.copy")
            dst = self._path(destination, write=True, operation="fs.copy")
            if self.context.safe_mode:
                return self.context.safe_copy(
                    src, dst, "fs.copy", overwrite=bool(overwrite)
                )
            return Path(_fs.copy(str(src), str(dst), overwrite=bool(overwrite))).as_posix()
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.copy", source, error)

    def fs_move(self, source, destination, overwrite=True):
        try:
            src = self._path(source, write=True, operation="fs.move")
            dst = self._path(destination, write=True, operation="fs.move")
            if self.context.safe_mode:
                return self.context.safe_move(
                    src, dst, "fs.move", overwrite=bool(overwrite)
                )
            return Path(_fs.move(str(src), str(dst), overwrite=bool(overwrite))).as_posix()
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.move", source, error)

    def fs_touch(self, path, exist_ok=True):
        try:
            target = self._path(path, write=True, operation="fs.touch")
            if self.context.safe_mode:
                return self.context.safe_touch(
                    target, "fs.touch", exist_ok=bool(exist_ok)
                )
            return _fs.touch(str(target), exist_ok=bool(exist_ok))
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.touch", path, error)

    def fs_chmod(self, path, mode):
        try:
            target = self._path(path, write=True, operation="fs.chmod")
            if self.context.safe_mode:
                return self.context.safe_chmod(target, mode, "fs.chmod")
            return _fs.chmod(str(target), mode)
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.chmod", path, error)

    def fs_stat(self, path):
        try:
            target = self._path(path, write=False, operation="fs.stat")
            if not self.context.safe_mode:
                return _fs.stat(str(target))
            info = self.context.safe_stat(target, "fs.stat")
            if info is None:
                return {"path": str(target), "exists": False}
            return {
                "path": str(target),
                "exists": True,
                "is_file": stat.S_ISREG(info.st_mode),
                "is_dir": stat.S_ISDIR(info.st_mode),
                "is_symlink": stat.S_ISLNK(info.st_mode),
                "size": info.st_size,
                "mode": info.st_mode,
                "permissions": format(info.st_mode & 0o777, "o"),
                "mtime": info.st_mtime,
                "ctime": info.st_ctime,
                "atime": info.st_atime,
            }
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.stat", path, error)

    def fs_symlink(self, target, link_path, exist_ok=False):
        try:
            link = self._path(link_path, write=True, operation="fs.symlink")
            if self.context.safe_mode:
                return self.context.safe_symlink(
                    str(target), link, "fs.symlink", exist_ok=bool(exist_ok)
                )
            return _fs.symlink(str(target), str(link), exist_ok=bool(exist_ok))
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.symlink", link_path, error)

    def fs_readlink(self, path):
        try:
            target = self.context.resolve_path(
                path,
                write=False,
                operation="fs.readlink",
                follow_final_symlink=False,
            )
            if self.context.safe_mode:
                return self.context.safe_readlink(target, "fs.readlink")
            return _fs.readlink(str(target))
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.readlink", path, error)

    def fs_watch(self, path, timeout_ms=1000, interval_ms=100):
        try:
            target = self._path(path, write=False, operation="fs.watch")
            if not self.context.safe_mode:
                return _fs.watch(
                    str(target),
                    timeout_ms=timeout_ms,
                    interval_ms=interval_ms,
                )

            def snapshot():
                info = self.context.safe_stat(target, "fs.watch")
                if info is None:
                    return {"exists": False}
                return {
                    "exists": True,
                    "size": info.st_size,
                    "mtime": info.st_mtime,
                    "mode": info.st_mode,
                }

            started = time.monotonic()
            timeout = timeout_ms / 1000.0
            interval = max(0.01, interval_ms / 1000.0)
            previous = snapshot()
            while time.monotonic() - started < timeout:
                time.sleep(interval)
                change = _fs._detect_change(previous, snapshot())
                if change:
                    change["path"] = str(target)
                    return change
            return None
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.watch", path, error)

    def fs_set_times(self, path, access_time=None, modified_time=None):
        try:
            target = self._path(path, write=True, operation="fs.set_times")
            if self.context.safe_mode:
                return self.context.safe_set_times(
                    target,
                    "fs.set_times",
                    access_time=access_time,
                    modified_time=modified_time,
                )
            return _fs.set_times(
                str(target),
                access_time=access_time,
                modified_time=modified_time,
            )
        except StdlibError:
            raise
        except Exception as error:
            raise_fs_error("fs.set_times", path, error)

    # Quiet 0.15.x aliases.
    fs_read = fs_read_text
    fs_write = fs_write_text
    fs_append = fs_append_text
    fs_mkdir = fs_create_dir
    fs_listdir = fs_list_dir

    def fs_rmdir(self, path):
        return self.fs_remove(path, recursive=False)


def build_native_bridge(interpreter):
    return _BoundFilesystem(interpreter)


def fs_read(path: str, encoding: str | None = "utf-8") -> str:
    return _fs.read(path, encoding=encoding or "utf-8")


def fs_read_text(path: str, encoding: str | None = "utf-8") -> str:
    return _fs.read_text(path, encoding=_utf8(encoding, "fs.read_text", path))


def fs_read_bytes(path: str) -> bytes:
    return _fs.read_bytes(path)


def fs_write(
    path: str,
    content: str,
    encoding: str | None = "utf-8",
) -> int:
    return _fs.write(path, content, encoding=encoding or "utf-8")


def fs_write_text(path: str, content: str, encoding: str | None = "utf-8") -> int:
    return _fs.write_text(path, content, encoding=_utf8(encoding, "fs.write_text", path))


def fs_write_bytes(path: str, data: bytes) -> int:
    return _fs.write_bytes(path, data)


def fs_append(
    path: str,
    content: str,
    encoding: str | None = "utf-8",
) -> int:
    return _fs.append(path, content, encoding=encoding or "utf-8")


def fs_append_text(path: str, content: str, encoding: str | None = "utf-8") -> int:
    return _fs.append_text(path, content, encoding=_utf8(encoding, "fs.append_text", path))


def fs_exists(path: str) -> bool:
    return _fs.exists(path)


def fs_is_file(path: str) -> bool:
    return _fs.is_file(path)


def fs_is_dir(path: str) -> bool:
    return _fs.is_dir(path)


def fs_list_dir(path: str, recursive: bool = False) -> list[str]:
    return _fs.list_dir(path, recursive=recursive)


def fs_listdir(path: str, recursive: bool = False) -> list[str]:
    return _fs.list_dir(path, recursive=recursive)


def fs_mkdir(path: str, parents: bool = True, exist_ok: bool = True) -> str:
    return _fs.mkdir(path, parents=parents, exist_ok=exist_ok)


def fs_create_dir(path: str, parents: bool = True, exist_ok: bool = True) -> str:
    return _fs.create_dir(path, parents=parents, exist_ok=exist_ok)


def fs_remove(path: str, recursive: bool = True) -> bool:
    return _fs.remove(path, recursive=recursive)


def fs_rmdir(path: str) -> bool:
    return _fs.remove(path, recursive=False)


def fs_copy(src: str, dst: str, overwrite: bool = True) -> str:
    return _fs.copy(src, dst, overwrite=overwrite)


def fs_move(src: str, dst: str, overwrite: bool = True) -> str:
    return _fs.move(src, dst, overwrite=overwrite)


def fs_touch(path: str, exist_ok: bool = True) -> str:
    return _fs.touch(path, exist_ok=exist_ok)


def fs_chmod(path: str, mode: int | str) -> bool:
    return _fs.chmod(path, mode)


def fs_stat(path: str) -> dict:
    return _fs.stat(path)


def fs_symlink(target: str, link_path: str, exist_ok: bool = False) -> bool:
    return _fs.symlink(target, link_path, exist_ok=exist_ok)


def fs_readlink(path: str) -> Optional[str]:
    return _fs.readlink(path)


def fs_watch(
    path: str,
    timeout_ms: int = 1000,
    interval_ms: int = 100,
) -> Optional[dict]:
    return _fs.watch(path, timeout_ms=timeout_ms, interval_ms=interval_ms)


def fs_set_times(
    path: str,
    access_time: float | None = None,
    modified_time: float | None = None,
) -> bool:
    return _fs.set_times(
        path,
        access_time=access_time,
        modified_time=modified_time,
    )


def fs_glob(pattern: str, recursive: bool = False) -> list[str]:
    return _fs.glob(pattern, recursive=recursive)


def fs_find_files(path: str, pattern: str = "*", recursive: bool = True) -> list[str]:
    return _fs.find_files(path, pattern=pattern, recursive=recursive)


def fs_disk_usage(path: str) -> dict:
    return _fs.disk_usage(path)


def fs_get_size(path: str, follow_symlinks: bool = True) -> int:
    return _fs.get_size(path, follow_symlinks=follow_symlinks)


def fs_rename(src: str, dst: str) -> str:
    return _fs.rename(src, dst)


def fs_read_lines(path: str, encoding: str | None = "utf-8") -> list[str]:
    return _fs.read_lines(path, encoding=encoding or "utf-8")


def fs_write_lines(path: str, lines: list[str], encoding: str | None = "utf-8") -> int:
    return _fs.write_lines(path, lines, encoding=encoding or "utf-8")


def fs_is_empty(path: str) -> bool:
    return _fs.is_empty(path)


def fs_walk(path: str) -> list[dict]:
    return _fs.walk(path)


def fs_temp_file(suffix: str = "", prefix: str = "tmp", dir: str | None = None) -> str:
    return _fs.temp_file(suffix=suffix, prefix=prefix, dir=dir)


def fs_temp_dir(prefix: str = "tmp", dir: str | None = None) -> str:
    return _fs.temp_dir(prefix=prefix, dir=dir)


__all__ = [
    "fs_read",
    "fs_read_text",
    "fs_read_bytes",
    "fs_write",
    "fs_write_text",
    "fs_write_bytes",
    "fs_append",
    "fs_append_text",
    "fs_exists",
    "fs_is_file",
    "fs_is_dir",
    "fs_list_dir",
    "fs_listdir",
    "fs_mkdir",
    "fs_create_dir",
    "fs_remove",
    "fs_rmdir",
    "fs_copy",
    "fs_move",
    "fs_touch",
    "fs_chmod",
    "fs_stat",
    "fs_symlink",
    "fs_readlink",
    "fs_watch",
    "fs_set_times",
    "fs_glob",
    "fs_find_files",
    "fs_disk_usage",
    "fs_get_size",
    "fs_rename",
    "fs_read_lines",
    "fs_write_lines",
    "fs_is_empty",
    "fs_walk",
    "fs_temp_file",
    "fs_temp_dir",
]
