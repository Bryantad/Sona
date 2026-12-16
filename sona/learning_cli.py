"""Thin examples/learning CLI; execution and Guide knowledge stay separate."""

from __future__ import annotations

import argparse
import json

from .localization import message, pad_terminal_label


def add_learning_parsers(subparsers) -> None:
    examples = subparsers.add_parser(
        "examples",
        help=message(
            "cli.help.command.examples", "List or run shipped, checked examples"
        ),
    )
    examples.add_argument(
        "--json", action="store_true",
        help=message("cli.help.examples.json", "Emit the example list as JSON"),
    )
    actions = examples.add_subparsers(dest="example_action")
    run = actions.add_parser(
        "run",
        help=message(
            "cli.help.examples.run",
            "Run one shipped example in a temporary workspace",
        ),
    )
    run.add_argument(
        "name", help=message("cli.help.examples.name", "Name of the shipped example")
    )
    run.add_argument(
        "--json", action="store_true", default=argparse.SUPPRESS,
        help=message("cli.help.examples.runJson", "Emit the example result as JSON"),
    )
    learn = subparsers.add_parser(
        "learn",
        help=message(
            "cli.help.command.learn",
            "Explore lessons or explicitly practice with the real runtime",
        ),
    )
    learn.add_argument(
        "topic", nargs="?",
        help=message("cli.help.learn.topic", "Lesson topic, or 'run' to execute practice"),
    )
    learn.add_argument(
        "lesson", nargs="?",
        help=message("cli.help.learn.lesson", "Topic after 'run'"),
    )
    learn.add_argument(
        "--json", action="store_true",
        help=message("cli.help.learn.json", "Emit the lesson or practice result as JSON"),
    )
    learn.add_argument(
        "--project-root", default=".",
        help=message(
            "cli.help.learn.projectRoot",
            "Existing project for explicit practice progress",
        ),
    )
    learn.add_argument(
        "--no-profile", action="store_true",
        help=message("cli.help.learn.noProfile", "Do not read or write learning state"),
    )
    learn.add_argument(
        "--mode", choices=("guided", "balanced", "expert"), default=None,
        help=message("cli.help.learn.mode", "Guidance mode for the lesson"),
    )


def _render(result: dict) -> str:
    learning = result["command"].startswith("learn")
    title = (
        message("cli.learn.title", "Sona Learning")
        if learning else message("cli.examples.title", "Sona Examples")
    )
    lines = [title, ""]
    if "examples" in result:
        lines.extend(f"  {entry['name']:<16} {entry['runtime']}" for entry in result["examples"])
        lines.extend([
            "",
            message("cli.examples.run", "Run: {command}", command="sona examples run <name>"),
            message(
                "cli.examples.evidence",
                "Python examples do not produce Native evidence. "
                "Native examples require matching Native Core.",
            ),
        ])
    elif "lessons" in result:
        lines.extend(
            f"  {entry['concept']:<16} {entry['familiarity']} ({entry['runtime']})"
            for entry in result["lessons"]
        )
        lines.extend([
            "",
            message("cli.learn.explore", "Explore: {command}", command="sona learn <topic>"),
            message(
                "cli.learn.practice", "Practice: {command}", command="sona learn run <topic>"
            ),
            message(
                "cli.learn.familiarity",
                "Familiarity is local, editable practice state, not a mastery score.",
            ),
        ])
    elif "checks" in result:
        lines.extend([
            pad_terminal_label(message("cli.examples.example", "Example")) + result["example"],
            pad_terminal_label(message("cli.examples.checks", "Checks")) + result["status"].upper(),
            pad_terminal_label(message("proof.runtime", "Runtime")) + result["runtime"],
            pad_terminal_label(message("cli.examples.workspace", "Workspace"))
            + message("cli.examples.temporary", "temporary"),
        ])
        for item in result["checks"]:
            lines.append(f"  {'OK' if item['passed'] else 'FAIL'} {item['id']}")
        if result["execution"]["stdout"]:
            lines.extend([
                "", message("cli.examples.output", "Program output"),
                result["execution"]["stdout"].rstrip("\n"),
            ])
        if result.get("receipt"):
            facts = result["receipt"]
            lines.extend([
                "",
                pad_terminal_label(message("proof.receipt", "Receipt")) + facts["status"].upper(),
                pad_terminal_label(message("proof.execution", "Execution"))
                + facts["execution"]["status"].upper(),
                message(
                    "cli.examples.integrity",
                    "Receipt validity is self-consistency, not producer authentication "
                    "or remote attestation.",
                ),
            ])
        if learning:
            progress = (
                message("cli.learn.recorded", "recorded locally")
                if result["progress_recorded"] else message("cli.learn.notRecorded", "not recorded")
            )
            lines.append(pad_terminal_label(message("cli.learn.progress", "Progress")) + progress)
    elif "lesson" in result:
        lesson = result["lesson"]
        lines.extend([
            lesson["explanation"]["text"], "", lesson["practice_command"],
            message("cli.learn.progressRule", lesson["progress_rule"]),
        ])
    if result.get("diagnostic"):
        diagnostic = result["diagnostic"]
        lines.extend([
            f"{diagnostic['diagnostic_id']}: {diagnostic['message']}",
            f"  hint: {diagnostic['hint']}",
        ])
    return "\n".join(lines)


def handle_learning_command(args) -> int:
    from .cli import safe_print
    from .example_catalog import ExampleError, load_manifest
    from .example_runner import run_example
    from .guide.learning import lesson, lessons, record_practice
    from .guide.models import GuideError
    from .guide.profile import default_profile, load_profile_state
    from .native_launcher import NativeProofLaunchError

    result = None
    try:
        if args.command == "examples":
            if args.example_action == "run":
                result = run_example(args.name)
            else:
                manifest = load_manifest()
                result = {
                    "schema_version": 1, "command": "examples", "status": "ok",
                    "manifest_revision": manifest["revision"], "examples": manifest["examples"],
                }
        else:
            profile = (
                default_profile()
                if args.no_profile
                else load_profile_state(args.project_root).profile
            )
            if args.topic == "run":
                selected = lesson(args.lesson, profile, mode=args.mode)
                result = run_example(selected["example"])
                result["command"] = "learn run"
                result["concept"] = selected["concept"]
                if result["status"] == "passed" and not args.no_profile:
                    result["profile"] = record_practice(args.project_root, selected["concept"])
                    result["progress_recorded"] = True
            elif args.lesson is not None:
                raise ExampleError(
                    "SONA-EXAMPLE-001", "Unexpected lesson argument.",
                    "Use `sona learn <topic>` or `sona learn run <topic>`.",
                )
            elif args.topic is None:
                result = {
                    "schema_version": 1, "command": "learn", "status": "ok",
                    "lessons": lessons(profile),
                }
            else:
                result = {"schema_version": 1, "command": "learn", "status": "ok",
                          "lesson": lesson(args.topic, profile, mode=args.mode)}
    except (ExampleError, GuideError, NativeProofLaunchError) as exc:
        diagnostic = {"diagnostic_id": exc.diagnostic_id, "message": exc.message, "hint": exc.hint}
        # Preserve passed execution checks if only the explicit profile write failed.
        result = {**(result or {}), "schema_version": 1, "command": args.command,
                  "status": "unavailable", "diagnostic": diagnostic, "progress_recorded": False}
    safe_print(json.dumps(result, sort_keys=True) if args.json else _render(result))
    return 0 if result["status"] in {"ok", "passed"} else 1
