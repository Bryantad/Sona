"""Sona Package Manager (SPM).

SPM is intentionally offline-first and local-only in Sona 0.15.x. Hardened
project and dependency state operations live in :mod:`sona.spm_core`; this
module preserves the public Python API, catalog generator, and command-line
surface.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

from .localization import active_locale, get_cli_locale, message, set_active_locale
from .spm_core import (
    DEFAULT_LOCK_NAME,
    DEFAULT_MANIFEST_NAME,
    DEFAULT_MODULES_DIR,
    DEFAULT_PROJECT_VERSION,
    LOCK_INTEGRITY_ALGORITHM,
    LOCK_SCHEMA_VERSION,
    MANIFEST_SCHEMA_VERSION,
    DependencySpec,
    SpmError,
    _project_root,
    add_dependency,
    init_project,
    install,
    list_deps,
    lock,
    verify_lock,
)

__all__ = [
    "DEFAULT_LOCK_NAME",
    "DEFAULT_MANIFEST_NAME",
    "DEFAULT_MODULES_DIR",
    "DEFAULT_PROJECT_VERSION",
    "LOCK_INTEGRITY_ALGORITHM",
    "LOCK_SCHEMA_VERSION",
    "MANIFEST_SCHEMA_VERSION",
    "DependencySpec",
    "SpmError",
    "add_dependency",
    "build_parser",
    "generate_catalog",
    "init_project",
    "install",
    "list_deps",
    "lock",
    "main",
    "verify_lock",
]


def generate_catalog(
    stdlib_path: Path | None = None,
    output: Path | None = None,
) -> dict[str, Any]:
    """Generate a user-facing module catalog from stdlib ``MANIFEST.json``."""
    if stdlib_path is None:
        stdlib_path = Path(__file__).parent / "stdlib"

    manifest_file = stdlib_path / "MANIFEST.json"
    if not manifest_file.exists():
        raise SpmError(
            "Standard-library MANIFEST.json is unavailable.",
            "SPM-CATALOG-001",
            localization_key="spm.error.catalogManifestUnavailable",
        )
    try:
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise SpmError(
            "Standard-library MANIFEST.json could not be read safely.",
            "SPM-CATALOG-002",
            localization_key="spm.error.catalogManifestUnreadable",
        ) from error

    categories = manifest.get("categories", {})
    try:
        from .stdlib_manifest import manifest_entries as canonical_entries

        modules_list = canonical_entries()
        canonical = True
    except Exception:
        modules_list = manifest.get("modules", [])
        canonical = False

    catalog_entries: list[dict[str, Any]] = []
    for module_entry in modules_list:
        if canonical and isinstance(module_entry, dict):
            module_name = module_entry["name"]
            source = module_entry.get("source", "legacy")
            status = module_entry.get("stability", "experimental")
            user_facing = module_entry.get("user_facing") is not False
        elif isinstance(module_entry, str):
            module_name = module_entry
            source = "legacy"
            status = "stable"
            user_facing = True
        elif isinstance(module_entry, dict) and isinstance(
            module_entry.get("name"),
            str,
        ):
            module_name = module_entry["name"]
            source = module_entry.get("source", "legacy")
            status = module_entry.get("stability", "preview")
            user_facing = module_entry.get("user_facing") is not False
        else:
            continue

        if (
            not user_facing
            or module_name.startswith("native_")
            or module_name
            in {"intrinsics", "native_intrinsics", "native_bridge"}
        ):
            continue

        entry: dict[str, Any] = {
            "name": module_name,
            "type": "stdlib",
            "status": status,
            "source": source,
        }
        if isinstance(module_entry, dict) and module_entry.get("category"):
            entry["category"] = module_entry["category"]

        if "category" not in entry and isinstance(categories, dict):
            for category_name, category_modules in categories.items():
                if (
                    isinstance(category_modules, list)
                    and (
                        module_name in category_modules
                        or module_name.split(".")[0] in category_modules
                    )
                ):
                    entry["category"] = category_name
                    break

        relative_module = module_name.replace(".", "/")
        smod_file = (
            Path(__file__).resolve().parents[1]
            / "stdlib"
            / f"{relative_module}.smod"
        )
        module_file = (
            smod_file
            if smod_file.exists()
            else stdlib_path / f"{relative_module}.py"
        )
        if not module_file.exists():
            module_file = stdlib_path / f"{module_name}.py"
        description = _module_description(module_file)
        if description:
            entry["description"] = description
        catalog_entries.append(entry)

    catalog: dict[str, Any] = {
        "version": manifest.get("version", DEFAULT_PROJECT_VERSION),
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "moduleCount": len(catalog_entries),
        "categories": list(categories.keys()) if isinstance(categories, dict) else [],
        "modules": catalog_entries,
    }
    if output:
        try:
            output.write_text(
                json.dumps(catalog, indent=2, ensure_ascii=True) + "\n",
                encoding="utf-8",
                newline="\n",
            )
        except OSError as error:
            raise SpmError(
                "Catalog output could not be written.",
                "SPM-CATALOG-003",
                localization_key="spm.error.catalogOutputWriteFailed",
            ) from error
    return catalog


def _module_description(module_file: Path) -> str:
    if not module_file.exists() or not module_file.is_file():
        return ""
    try:
        content = module_file.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""
    if module_file.suffix == ".smod":
        for line in content.splitlines():
            stripped = line.strip()
            if not stripped.startswith("#"):
                continue
            comment = stripped.lstrip("#").strip()
            if not comment or comment.endswith(".smod"):
                continue
            if comment.lower().startswith("purpose:"):
                comment = comment.split(":", 1)[1].strip()
            return comment
        return ""
    if content.startswith('"""'):
        end = content.find('"""', 3)
        if end > 3:
            return content[3:end].strip().split("\n")[0]
    return ""


def _cmd_init(args: argparse.Namespace) -> int:
    root = _project_root(args.root)
    path = init_project(root, name=args.name, version=args.version)
    print(message("spm.init.completed", "Initialized {path}", path=path))
    return 0


def _cmd_add(args: argparse.Namespace) -> int:
    root = _project_root(args.root)
    development = bool(getattr(args, "dev", False))
    add_dependency(root, args.name, args.path, dev=development)
    dependency_type = message(
        "spm.add.kind.devDependency" if development else "spm.add.kind.dependency",
        "dev dependency" if development else "dependency",
    )
    print(
        message(
            "spm.add.completed",
            "Added {kind} '{name}' -> {path}",
            kind=dependency_type,
            name=args.name,
            path=args.path,
        )
    )
    return 0


def _cmd_install(args: argparse.Namespace) -> int:
    root = _project_root(args.root)
    result = install(root, include_dev=bool(getattr(args, "dev", False)))
    for name in result["installed"]:
        print(message("spm.install.item", "Installed: {name}", name=name))
    print(
        message(
            "spm.install.modulesDir",
            "Modules dir: {path}",
            path=result["modulesDir"],
        )
    )
    print(
        message(
            "spm.lock.summary",
            "Lock: schema-{schema} ({algorithm})",
            schema=result["lockSchema"],
            algorithm=result["integrityAlgorithm"],
        )
    )
    return 0


def _cmd_list(args: argparse.Namespace) -> int:
    root = _project_root(args.root)
    dependencies = list_deps(root)
    if not dependencies:
        print(message("spm.list.empty", "No dependencies"))
        return 0
    for dependency in dependencies:
        print(
            message(
                "spm.list.item",
                "{name} -> {path}",
                name=dependency.name,
                path=dependency.path,
            )
        )
    return 0


def _cmd_lock(args: argparse.Namespace) -> int:
    root = _project_root(args.root)
    result = lock(root)
    print(
        message(
            "spm.lock.completed",
            "Locked {count} package(s) to {filename} with {algorithm}",
            count=len(result["packages"]),
            filename=DEFAULT_LOCK_NAME,
            algorithm=result["integrityAlgorithm"],
        )
    )
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    root = _project_root(args.root)
    result = verify_lock(root)
    mismatched = result["mismatched"]
    missing = result["missing"]
    manifest_mismatched = result["manifestMismatched"]
    print(
        message(
            "spm.verify.count",
            "Verified: {count} OK",
            count=len(result["ok"]),
        )
    )
    print(
        message(
            "spm.lock.summary",
            "Lock: schema-{schema} ({algorithm})",
            schema=result["schema"],
            algorithm=result["integrityAlgorithm"],
        )
    )

    if missing:
        print(
            message(
                "spm.verify.missingHeading",
                "Missing ({count}):",
                count=len(missing),
            )
        )
        for name in missing:
            print(f"  - {name}")
    if mismatched:
        print(
            message(
                "spm.verify.integrityHeading",
                "Integrity mismatch ({count}):",
                count=len(mismatched),
            )
        )
        for item in mismatched:
            print(
                message(
                    "spm.verify.integrityItem",
                    "  - {name}: expected {expected}..., got {actual}...",
                    name=item["name"],
                    expected=item["expected"][:16],
                    actual=item["actual"][:16],
                )
            )
    if manifest_mismatched:
        print(
            message(
                "spm.verify.manifestHeading",
                "Manifest mismatch ({count}):",
                count=len(manifest_mismatched),
            )
        )
        for name in manifest_mismatched:
            print(f"  - {name}")
    if missing or mismatched or manifest_mismatched:
        return 1
    print(message("spm.verify.success", "All packages verified."))
    return 0


def _cmd_catalog(args: argparse.Namespace) -> int:
    output = Path(args.output) if args.output else None
    catalog = generate_catalog(output=output)
    if output:
        print(message("spm.catalog.written", "Catalog written to {path}", path=output))
        return 0

    print(message("spm.catalog.title", "Sona stdlib v{version}", version=catalog["version"]))
    print(
        message(
            "spm.catalog.moduleCount",
            "Total modules: {count}",
            count=catalog["moduleCount"],
        )
    )
    print(
        message(
            "spm.catalog.categories",
            "Categories: {categories}",
            categories=", ".join(catalog["categories"]),
        )
    )
    if args.verbose:
        print("\n" + message("spm.catalog.modulesHeading", "Modules:"))
        for module in catalog["modules"]:
            category = module.get("category", "uncategorized")
            description = module.get("description", "")
            suffix = f": {description}" if description else ""
            print(
                message(
                    "spm.catalog.moduleItem",
                    "  [{category}] {name}{suffix}",
                    category=category,
                    name=module["name"],
                    suffix=suffix,
                )
            )
    return 0


def build_parser(prog: str = "spm") -> argparse.ArgumentParser:
    parser = _SpmArgumentParser(
        prog=prog,
        description=message(
            "spm.help.description", "Sona Package Manager (local paths only)"
        ),
    )
    parser.add_argument(
        "--root",
        help=message("spm.help.root", "Project root (defaults to cwd)"),
        default=None,
    )
    subcommands = parser.add_subparsers(
        dest="command", title=message("spm.help.commands", "commands")
    )

    init_parser = subcommands.add_parser(
        "init", help=message("spm.help.init", "Create sona.json manifest")
    )
    init_parser.add_argument(
        "--name", default=None, help=message("spm.help.projectName", "Project name")
    )
    init_parser.add_argument(
        "--version",
        default=DEFAULT_PROJECT_VERSION,
        help=message("spm.help.projectVersion", "Project version"),
    )
    init_parser.set_defaults(func=_cmd_init)

    add_parser = subcommands.add_parser(
        "add", help=message("spm.help.add", "Add a local-path dependency")
    )
    add_parser.add_argument(
        "name", help=message("spm.help.dependencyName", "Dependency name (import name)")
    )
    add_parser.add_argument(
        "path",
        help=message("spm.help.dependencyPath", "Local path to dependency (file or folder)"),
    )
    add_parser.add_argument(
        "--dev",
        "-D",
        action="store_true",
        help=message("spm.help.devDependency", "Add as dev dependency"),
    )
    add_parser.set_defaults(func=_cmd_add)

    install_parser = subcommands.add_parser(
        "install",
        help=message(
            "spm.help.install",
            "Stage, verify, and atomically install local dependencies",
        ),
    )
    install_parser.add_argument(
        "--dev",
        "-D",
        action="store_true",
        help=message("spm.help.installDev", "Also install dev dependencies"),
    )
    install_parser.set_defaults(func=_cmd_install)

    list_parser = subcommands.add_parser(
        "list", help=message("spm.help.list", "List dependencies")
    )
    list_parser.set_defaults(func=_cmd_list)

    lock_parser = subcommands.add_parser(
        "lock",
        help=message(
            "spm.help.lock", f"Generate deterministic {DEFAULT_LOCK_NAME}"
        ),
    )
    lock_parser.set_defaults(func=_cmd_lock)

    verify_parser = subcommands.add_parser(
        "verify",
        help=message(
            "spm.help.verify", "Verify installed packages against the dependency lock"
        ),
    )
    verify_parser.set_defaults(func=_cmd_verify)

    catalog_parser = subcommands.add_parser(
        "catalog",
        help=message(
            "spm.help.catalog", "Generate module catalog from stdlib MANIFEST.json"
        ),
    )
    catalog_parser.add_argument(
        "--output", "-o", help=message("spm.help.catalogOutput", "Output file path")
    )
    catalog_parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help=message("spm.help.catalogVerbose", "Show all modules"),
    )
    catalog_parser.set_defaults(func=_cmd_catalog)
    return parser


class _SpmArgumentParser(argparse.ArgumentParser):
    """Argument parser with Sona's localized help labels and usage prefix."""

    def __init__(self, *args, **kwargs):
        from .cli import SonaHelpFormatter

        kwargs.setdefault("formatter_class", SonaHelpFormatter)
        super().__init__(*args, **kwargs)
        self._positionals.title = message(
            "cli.help.positionalArguments", "positional arguments"
        )
        self._optionals.title = message("cli.help.optionalArguments", "options")
        for action in self._actions:
            if action.option_strings == ["-h", "--help"]:
                action.help = message(
                    "spm.help.showHelp", "show this help message and exit"
                )

    def error(self, detail_text: str) -> None:
        """Localize common argparse prose while keeping command tokens stable."""
        from .cli import _localize_common_argument_error

        self.print_usage(sys.stderr)
        detail_text = _localize_common_argument_error(detail_text)
        self.exit(
            2,
            f"{self.prog}: {message('spm.error.prefix', 'error')}: {detail_text}\n",
        )


def main(
    argv: list[str] | None = None,
    *,
    prog: str = "spm",
    locale: str | None = None,
) -> int:
    previous_locale = active_locale()
    set_active_locale(get_cli_locale(locale))
    try:
        parser = build_parser(prog)
        args = parser.parse_args(argv)
        function = getattr(args, "func", None)
        if not callable(function):
            parser.print_help()
            return 2
        try:
            return int(function(args))
        except SpmError as error:
            detail = str(error)
            if error.localization_key is not None:
                localized_detail = message(
                    error.localization_key,
                    str(error).split(": ", 1)[-1],
                    **error.localization_values,
                )
                detail = f"{error.code}: {localized_detail}"
            elif error.code == "SPM-STATE-001":
                detail = message(
                    "spm.error.stateFileMissing",
                    "Package state file is missing or is not a regular file.",
                )
                detail = f"{error.code}: {detail}"
            print(f"{message('spm.error.prefix', 'error')}: {detail}")
            return 1
        except Exception:
            print(
                f"{message('spm.error.prefix', 'error')}: "
                f"SPM-900: {message('spm.error.genericFailure', 'Package command failed safely.')}"
            )
            return 1
    finally:
        set_active_locale(previous_locale)


if __name__ == "__main__":
    raise SystemExit(main())
