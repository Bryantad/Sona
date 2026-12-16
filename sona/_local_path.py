"""Local file selection for the two opt-in 0.17 workflows."""

import os
import re
import stat
from pathlib import Path


def local_path(path: Path, *, receipt: bool = False) -> Path:
    """Reject non-local names before attempting a stat or resolving links."""
    if str(path).startswith(("//", "\\\\")):
        raise ValueError
    absolute = path.absolute()
    if not receipt and ".." in absolute.parts:
        raise ValueError
    if os.name == "nt":
        import ctypes

        if not re.fullmatch(r"[A-Za-z]:", absolute.drive) or absolute.is_reserved():
            raise ValueError
        if any(":" in p or (p != ".." and p.endswith((" ", "."))) for p in absolute.parts[1:]):
            raise ValueError
        drive_type = ctypes.windll.kernel32.GetDriveTypeW
        drive_type.argtypes = [ctypes.c_wchar_p]
        drive_type.restype = ctypes.c_uint
        if drive_type(absolute.anchor) not in (2, 3, 6):
            raise ValueError
    # The receipt verifier owns final-file validation and the only content read.
    # Check intermediate links before it can follow them to another volume.
    for part in (*reversed(absolute.parents), absolute):
        try:
            info = part.lstat()
        except FileNotFoundError:
            if receipt and part == absolute:
                break  # Preserve the verifier's missing-file diagnostic.
            raise
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError
    return absolute
