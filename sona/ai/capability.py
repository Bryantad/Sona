"""Capability operations that remain explicitly unsupported in this release.

The former deterministic placeholders emitted pseudo-plans and fabricated
review scores. Keep the public call surface fail-closed until genuine,
documented implementations are available.
"""
from __future__ import annotations

from typing import Any

from ..flags import get_flags


def ai_plan(goal: str, context: str | None = None) -> dict[str, Any]:
    flags = get_flags()
    if not flags.enable_capabilities:
        raise RuntimeError("Capabilities feature disabled (enable flag)")
    raise NotImplementedError(
        "ai-plan is unsupported in this release; no plan was generated."
    )


def ai_review(artifact: str, criteria: str | None = None) -> dict[str, Any]:
    flags = get_flags()
    if not flags.enable_capabilities:
        raise RuntimeError("Capabilities feature disabled (enable flag)")
    raise NotImplementedError(
        "ai-review is unsupported in this release; no score or recommendation was produced."
    )
