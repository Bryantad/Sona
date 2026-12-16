"""Private host intrinsics for Sona-authored stdlib modules.

This module is intentionally not a user-facing stdlib module. Public APIs live
in ``stdlib/*.smod`` and call only these small primitives where Sona cannot yet
implement the capability itself.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import time
import uuid
from typing import Any


def _coerce_bytes(value: Any) -> bytes:
    if isinstance(value, bytes):
        return value
    if isinstance(value, bytearray):
        return bytes(value)
    if isinstance(value, list):
        return bytes(int(item) & 0xFF for item in value)
    if value is None:
        return b""
    return str(value).encode("utf-8")


def intrinsic_random_bytes(length: int = 32) -> list[int]:
    return list(os.urandom(max(0, int(length))))


def intrinsic_sha256(data: Any) -> str:
    return hashlib.sha256(_coerce_bytes(data)).hexdigest()


def intrinsic_sha512(data: Any) -> str:
    return hashlib.sha512(_coerce_bytes(data)).hexdigest()


def intrinsic_md5(data: Any) -> str:
    return hashlib.md5(_coerce_bytes(data), usedforsecurity=False).hexdigest()


def intrinsic_sha1(data: Any) -> str:
    return hashlib.sha1(_coerce_bytes(data), usedforsecurity=False).hexdigest()


def intrinsic_blake2b(data: Any, digest_size: int = 64) -> str:
    return hashlib.blake2b(
        _coerce_bytes(data), digest_size=int(digest_size)
    ).hexdigest()


def intrinsic_sha3_256(data: Any) -> str:
    return hashlib.sha3_256(_coerce_bytes(data)).hexdigest()


def intrinsic_sha3_512(data: Any) -> str:
    return hashlib.sha3_512(_coerce_bytes(data)).hexdigest()


def intrinsic_hmac_sha256(key: Any, message: Any) -> str:
    return hmac.new(_coerce_bytes(key), _coerce_bytes(message), hashlib.sha256).hexdigest()


def intrinsic_constant_time_eq(a: Any, b: Any) -> bool:
    return hmac.compare_digest(_coerce_bytes(a), _coerce_bytes(b))


def intrinsic_uuid_v4() -> str:
    return str(uuid.uuid4())


def intrinsic_now() -> int:
    return int(time.time())


def intrinsic_base64_encode(data: Any) -> str:
    return base64.urlsafe_b64encode(_coerce_bytes(data)).rstrip(b"=").decode("ascii")


def intrinsic_base64_standard_encode(data: Any) -> str:
    return base64.b64encode(_coerce_bytes(data)).decode("ascii")


def intrinsic_pbkdf2_sha256(
    password: Any,
    salt_b64: Any,
    iterations: int,
    dklen: int = 32,
) -> str | None:
    """Derive a standard-base64 PBKDF2-HMAC-SHA256 key from a stored salt."""
    try:
        if isinstance(iterations, bool):
            return None
        if isinstance(iterations, int):
            rounds = iterations
        elif isinstance(iterations, str) and iterations.isdecimal():
            rounds = int(iterations)
        else:
            return None
        key_length = int(dklen)
        if not 1 <= rounds <= 2_000_000:
            return None
        if not 1 <= key_length <= 64:
            return None
        salt = base64.b64decode(str(salt_b64).encode("ascii"), validate=True)
        if len(salt) < 16:
            return None
    except (TypeError, ValueError, UnicodeError):
        return None
    key = hashlib.pbkdf2_hmac(
        "sha256", _coerce_bytes(password), salt, rounds, dklen=key_length
    )
    return base64.b64encode(key).decode("ascii")


def intrinsic_pbkdf2_sha256_hex(
    password: Any,
    salt: Any,
    iterations: int,
    dklen: int = 32,
) -> str | None:
    """Derive a bounded PBKDF2-HMAC-SHA256 key and return its hex encoding."""
    try:
        if isinstance(iterations, bool):
            return None
        if isinstance(iterations, int):
            rounds = iterations
        elif isinstance(iterations, str) and iterations.isdecimal():
            rounds = int(iterations)
        else:
            return None
        if isinstance(dklen, bool):
            return None
        if isinstance(dklen, int):
            key_length = dklen
        elif isinstance(dklen, str) and dklen.isdecimal():
            key_length = int(dklen)
        else:
            return None
        if not 1 <= rounds <= 2_000_000:
            return None
        if not 1 <= key_length <= 64:
            return None
    except (TypeError, ValueError, UnicodeError):
        return None
    key = hashlib.pbkdf2_hmac(
        "sha256", _coerce_bytes(password), _coerce_bytes(salt), rounds, dklen=key_length
    )
    return key.hex()


def intrinsic_base64_decode(data: Any) -> str:
    text = str(data)
    padding = "=" * ((4 - len(text) % 4) % 4)
    raw = base64.urlsafe_b64decode((text + padding).encode("ascii"))
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return "".join(chr(byte) for byte in raw)


__all__ = [
    "intrinsic_base64_decode",
    "intrinsic_base64_encode",
    "intrinsic_base64_standard_encode",
    "intrinsic_blake2b",
    "intrinsic_constant_time_eq",
    "intrinsic_hmac_sha256",
    "intrinsic_md5",
    "intrinsic_now",
    "intrinsic_pbkdf2_sha256",
    "intrinsic_pbkdf2_sha256_hex",
    "intrinsic_random_bytes",
    "intrinsic_sha1",
    "intrinsic_sha256",
    "intrinsic_sha512",
    "intrinsic_sha3_256",
    "intrinsic_sha3_512",
    "intrinsic_uuid_v4",
]
