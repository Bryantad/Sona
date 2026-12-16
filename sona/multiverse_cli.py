"""Explicit, read-only CLI view of the opt-in Native simulation worker."""

import argparse
import json
from pathlib import Path

from .localization import message


def register(subparsers) -> None:
    help_text = message(
        "multiverse.help", "SIMULATED: compare three virtual worlds with a local Native runner"
    )
    group = subparsers.add_parser(
        "multiverse", help=help_text, description=help_text, allow_abbrev=False
    )
    commands = group.add_subparsers(dest="multiverse_command", required=True)
    run = commands.add_parser("run", help=help_text, description=help_text, allow_abbrev=False)
    run.add_argument(
        "source", type=Path, help=message("multiverse.source", "Local .sona source file")
    )
    run.add_argument(
        "--scenario",
        required=True,
        help=message("multiverse.scenario", "Built-in scenario: save-game"),
    )
    run.add_argument(
        "--json",
        action="store_true",
        help=message("cli.help.proof.jsonArg", "Print machine-readable JSON"),
    )
    # Editor snapshots use the same coordinator; no separate runner override.
    run.add_argument("--expect-source-sha256", help=argparse.SUPPRESS)


_STATUS = {
    "completed": "completed",
    "write_denied": "write denied",
    "storage_full": "write failed (storage full)",
    "program_error": "program failed",
}
_ERRORS = {
    "runner_unavailable": (
        "Select a matching Native installation with its simulation worker using SONA_NATIVE_BINARY."
    ),
    "invalid_source": "Check the local .sona file for changes, syntax or read errors.",
    "invalid_scenario": "Use --scenario save-game.",
    "unsupported": "This simulation does not support the requested operation or import.",
    "limit_exceeded": "Simulation limit exceeded. Try a smaller program.",
    "cancelled": "Simulation cancelled.",
    "internal_error": "Simulation failed. No comparison is available.",
}


def _event(world, index):
    if index > len(world["events"]):
        return message("multiverse.end", "end of trace")
    event = world["events"][index - 1]
    return f"{event['operation']} ({event['outcome']})"


def _human(report):
    title = "Sona Multiverse  |  SIMULATED"
    if report["status"] == "error":
        diagnostic = report["diagnostic"]
        reason = diagnostic["reason"]
        explanation = message("multiverse." + reason, _ERRORS[reason])
        return f"{title}\n{diagnostic['diagnostic_id']}: {explanation}"

    lines = [
        f"{title}  |  {report['scenario']['id']}",
        message("multiverse.scope", "Virtual files only. This is not Proof of execution."),
    ]
    normal = report["worlds"][0]
    for i, world in enumerate(report["worlds"]):
        status = world["reason"] or world["terminal"]
        grant = (
            message("multiverse.granted", "granted")
            if world["grants"]["filesystem_write"]
            else message("multiverse.denied", "denied")
        )
        lines.extend(
            [
                "",
                message(
                    "multiverse.summary",
                    "{profile}  |  {status}  |  write: {grant}  |  stdout: {size} B",
                    profile=world["profile"],
                    status=message("multiverse." + status, _STATUS[status]),
                    grant=grant,
                    size=world["stdout"]["bytes"],
                ),
            ]
        )
        if i:
            index = report["comparisons"][i - 1]["first_difference"]
            detail = (
                message("multiverse.same", "No event differs from normal.")
                if index is None
                else message(
                    "multiverse.first",
                    "First difference at event {index}: {before} → {after}",
                    index=index,
                    before=_event(normal, index),
                    after=_event(world, index),
                )
            )
            lines.append("  " + detail)
    return "\n".join(lines)


def handle(args, emit) -> int:
    from . import _multiverse_transport as transport

    try:
        report = transport.run_selected(
            args.source, args.scenario, expected_digest=args.expect_source_sha256
        )
    except KeyboardInterrupt:
        report = transport._error("cancelled")
    except Exception:
        # Never forward paths, worker text or exception bodies across the CLI boundary.
        report = transport._error("internal_error")
    if args.json:
        emit(json.dumps(report, sort_keys=True, allow_nan=False, separators=(",", ":")))
    else:
        emit(_human(report))
    return 0 if report["status"] == "ok" else 1
