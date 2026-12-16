"""Read-only comparison of verified Native Proof facts, never execution."""

from __future__ import annotations

import re
from collections import Counter
from itertools import zip_longest
from pathlib import Path
from typing import Any

from . import proof
from ._local_path import local_path
from .localization import message

SCHEMA = {"schema_id": "sona.proof-diff.schema-1", "schema_version": 1}
Report = dict[str, Any]
Effect = tuple[str, str, str, str | None, str | None]


def _identity(record):
    # Schema-1 allows extra keys: compare only the two validated fields.
    return None if record is None else (record["sha256"], record["bytes"])


def _context(facts):
    program, engine = facts["program"], facts["engine"]
    runtime = engine.get("runtime_identity", {})
    return {
        "program.kind": program["kind"],
        "program.source": _identity(program["source"]),
        "program.container": _identity(program.get("container")),
        "sona_version": facts["sona_version"],
        "engine": tuple(
            engine[k] for k in ("name", "python_required", "python_embedded", "fallback_used")
        ),
        "engine.native_binary": _identity(runtime.get("native_binary")),
        "engine.source_revision": runtime.get("source_revision"),
        "guardian_bound": facts["guardian_bound"],
    }


def _effect_key(event) -> Effect:
    return (
        event["scope"],
        event["operation"],
        event["outcome"],
        event.get("effect"),
        event.get("support"),
    )


def _effects(before, after, limitations):
    counts = (Counter(), Counter())
    first = None
    for index, pair in enumerate(zip_longest(map(_effect_key, before), map(_effect_key, after)), 1):
        if first is None and pair[0] != pair[1]:
            first = index
        for side, entry in enumerate(pair):
            if entry is not None:
                counts[side][entry] += 1

    # Compare exact tuples first. Redact legacy labels before grouping for display.
    left, right = counts
    hidden_changed = False
    projected = (Counter(), Counter())
    for entry in left.keys() | right.keys():
        key = entry
        if entry[3] is None:
            limitations.add("unclassified_effects")
            hidden_changed |= left[entry] != right[entry]
            key = (None, None, entry[2], "UNCLASSIFIED", None)
        for side in (0, 1):
            projected[side][key] += counts[side][entry]

    rows = []
    for key in sorted(projected[0], key=lambda row: tuple(part or "" for part in row)):
        old, new = (side[key] for side in projected)
        if old != new:
            scope, operation, outcome, effect, support = key
            rows.append(
                {
                    "scope": scope,
                    "operation": operation,
                    "effect": effect,
                    "support": support,
                    "outcome": outcome,
                    "before": old,
                    "after": new,
                    "delta": new - old,
                }
            )
    return {
        "sequence_changed": first is not None,
        "first_difference": first,
        "order_only": first is not None and left == right,
        "unclassified_counts_changed": hidden_changed,
        "deltas": rows,
    }


def _summary(facts):
    return {
        "receipt_hash": facts["receipt_hash"],
        "execution_status": facts["execution"]["status"],
        "exit_code": facts["execution"]["exit_code"],
    }


def compare_verified(before: Report, after: Report) -> Report:
    """Inputs must be normalized outputs of proof.verify_receipt, not raw JSON."""
    a, b = _context(before), _context(after)
    context_changes = sorted(key for key in a if a[key] != b[key])
    limitations = {
        "guardian_trust_not_checked",
        "instrumented_effects_only",
        "targets_not_comparable",
    }
    for key, flag in (
        ("engine.native_binary", "binary_identity_missing"),
        ("engine.source_revision", "source_revision_missing"),
    ):
        if a[key] is None or b[key] is None:
            limitations.add(flag)

    old, new = before["execution"], after["execution"]
    execution_changed = any(old[key] != new[key] for key in ("status", "exit_code"))
    output = {
        stream + "_changed": _identity(old[stream]) != _identity(new[stream])
        for stream in ("stdout", "stderr")
    }
    grants = [
        {"name": key, "before": before["capabilities"][key], "after": after["capabilities"][key]}
        for key in proof.CAPABILITY_FIELDS
        if before["capabilities"][key] != after["capabilities"][key]
    ]
    effects = _effects(before["effects"], after["effects"], limitations)
    return {
        **SCHEMA,
        "status": "ok",
        "before": _summary(before),
        "after": _summary(after),
        "changed": execution_changed
        or any(output.values())
        or bool(grants)
        or effects["sequence_changed"],
        "context_changed": bool(context_changes),
        "context_changes": context_changes,
        "execution_changed": execution_changed,
        "output": output,
        "capabilities": grants,
        "effects": effects,
        "limitations": sorted(limitations),
    }


def internal_error() -> Report:
    return {
        **SCHEMA,
        "status": "error",
        "side": None,
        "diagnostic": {"diagnostic_id": "PROOF-DIFF-001", "code": None},
    }


def _verify_local(path):
    if path is not None and str(path).strip():
        name = str(path)
        try:
            if name.startswith(("//", "\\\\")) or re.match(r"[A-Za-z][A-Za-z0-9+.-]*://", name):
                raise ValueError
            local_path(Path(name).expanduser(), receipt=True)
        except (ValueError, OSError, RuntimeError) as exc:
            raise proof.ProofDiagnostic(
                "PROOF-VERIFY-002", "E0601",
                "Proof Mode receipt could not be read safely.",
                "Provide a regular local receipt file.",
            ) from exc
    return proof.verify_receipt(path)


def diff_receipts(before, after) -> Report:
    """Verify once per argument, stopping before the second read on failure."""
    verified = []
    try:
        for side, path in (("before", before), ("after", after)):
            try:
                verified.append(_verify_local(path))
            except proof.ProofDiagnostic as error:
                return {
                    **SCHEMA,
                    "status": "invalid",
                    "side": side,
                    "diagnostic": {"diagnostic_id": error.diagnostic_id, "code": error.code},
                }
        return compare_verified(*verified)
    except Exception:
        # This is the public error boundary. Never surface arbitrary exception text.
        return internal_error()


def render_diff(report: Report) -> str:
    if report["status"] == "error":
        return message(
            "proof.diff.error", "PROOF-DIFF-001: Comparison failed; no result was produced."
        )
    if report["status"] == "invalid":
        diag = report["diagnostic"]
        return message(
            "proof.diff.invalid",
            "{side} receipt rejected: {id} [{code}]",
            side=report["side"],
            id=diag["diagnostic_id"],
            code=diag["code"],
        )

    lines = [message("proof.diff.title", "Sona Proof Diff"), ""]
    for side, label in (
        ("before", message("proof.diff.before", "Before")),
        ("after", message("proof.diff.after", "After")),
    ):
        entry = report[side]
        lines.append(
            f"{label}: {entry['execution_status']} ({entry['exit_code']})  {entry['receipt_hash']}"
        )
    changed_streams = [s for s in ("stdout", "stderr") if report["output"][s + "_changed"]]
    if changed_streams:
        lines.append(
            message(
                "proof.diff.streams",
                "Output changed: {streams}",
                streams=", ".join(changed_streams),
            )
        )
    else:
        lines.append(message("proof.diff.sameOutput", "stdout and stderr digests and sizes match."))
    if report["capabilities"]:
        lines += ["", message("proof.diff.grants", "Capability changes")]
        states = (message("proof.diff.off", "denied"), message("proof.diff.on", "granted"))
        for row in report["capabilities"]:
            lines.append(f"  {row['name']}  {states[row['before']]} -> {states[row['after']]}")
    effects = report["effects"]
    if effects["sequence_changed"]:
        lines += [
            "",
            message(
                "proof.diff.first",
                "First different effect: {index}",
                index=effects["first_difference"],
            ),
        ]
        if effects["order_only"]:
            lines.append(message("proof.diff.order", "Only the order of effects changed."))
        if effects["unclassified_counts_changed"]:
            lines.append(
                message("proof.diff.unknown", "Unclassified operations changed; labels withheld.")
            )
        for row in effects["deltas"]:
            name = "  ".join(
                filter(None, (row["effect"], row["operation"], row["outcome"], row["support"]))
            )
            lines.append(f"  {name}  {row['before']} -> {row['after']} ({row['delta']:+d})")
    if report["context_changed"]:
        lines += [
            "",
            message(
                "proof.diff.context",
                "Context changed: {fields}",
                fields=", ".join(report["context_changes"]),
            ),
        ]
    lines += [
        "",
        message("proof.diff.changed", "Recorded behavior changed.")
        if report["changed"]
        else message("proof.diff.same", "No change in compared observations."),
        message(
            "proof.diff.limits",
            "Recorded effects only. Targets cannot be compared. Guardian trust not checked.",
        ),
    ]
    optional = sorted(
        set(report["limitations"])
        - {"guardian_trust_not_checked", "instrumented_effects_only", "targets_not_comparable"}
    )
    if optional:
        lines.append(
            message("proof.diff.coverage", "Limited coverage: {flags}", flags=", ".join(optional))
        )
    return "\n".join(lines)
