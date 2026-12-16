"""Shared deterministic secret redaction."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

_KEY = re.compile(
    r"(?i)(?:^credential$|(?:^|[_-])(api[_-]?key|authorization|password|secret|"
    r"(?:access|refresh|id|auth)[_-]?token|token|"
    r"(?:private|ssh|signing|secret)[_-]?key|passphrase)$)"
)
_SENSITIVE_LABEL = (
    r"(?:[A-Za-z0-9.-]+[_-])*(?:credential|authorization|api[_-]?key|"
    r"password|passwd|secret(?:[_-](?:access|key))?|access[_-]key|"
    r"private[_-]?key|ssh[_-]?key|signing[_-]?key|"
    r"(?:access|refresh|id|auth)?[_-]?token|passphrase)"
)
_VALUE = re.compile(
    rf"""(?ix)
    (?P<auth_scheme>\b(?:bearer|basic)\s+)(?P<auth_token>\S+)
    |
    (?P<key_quote>[\"']?)
    (?P<label>{_SENSITIVE_LABEL})
    (?P=key_quote)
    (?P<separator>\s*[:=]\s*)
    (?:(?P<scheme>basic|bearer)\s+)?
    (?P<value_quote>[\"']?)
    (?P<value>[^\s,;\"'`]+)
    (?P=value_quote)
    """
)


def redact_text(value: str) -> str:
    def replace(match: re.Match[str]) -> str:
        if match.group("auth_scheme") is not None:
            return f"{match.group('auth_scheme')}[redacted]"
        return (
            f"{match.group('key_quote')}{match.group('label')}"
            f"{match.group('key_quote')}{match.group('separator')}"
            f"{(match.group('scheme') + ' ') if match.group('scheme') else ''}"
            f"{match.group('value_quote')}[redacted]{match.group('value_quote')}"
        )

    return _VALUE.sub(replace, str(value))


def is_sensitive_key(key: str) -> bool:
    return bool(_KEY.search(str(key)))


def redact(value: Any, *, key: str = "") -> Any:
    if key and is_sensitive_key(key):
        return "[redacted]"
    if isinstance(value, dict):
        return {str(k): redact(v, key=str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [redact(item) for item in value]
    if isinstance(value, str):
        return redact_text(value)
    return value


def redact_command_argv(commands: Iterable[Iterable[Any]]) -> list[list[str]]:
    """Preserve argv shape while excluding every raw command token from output.

    Command arguments are opaque: secrets may be positional or use arbitrary
    option names, so pattern-based redaction cannot provide a safe receipt
    boundary. Callers retain the original argv in memory for execution; only
    serialized records use these placeholders.
    """
    return [["[redacted]" for _ in command] for command in commands]
