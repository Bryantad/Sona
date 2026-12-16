"""
Sona v0.17.0 - Enhanced Interpreter with Full Loop Support
========================================================

Production-grade interpreter with complete language feature support.
Includes all control flow constructs, module system, and cognitive features.

Features:
- Full control flow (if/else/elif, while, for, repeat)
- Break/continue statements
- Module system (import/export)
- AI integration statements
- Cognitive programming support
- Try/catch/finally exception handling
- Function definitions with parameters
- Class definitions and methods
- Complete expression evaluation
"""

import ast
import hashlib
import os
import warnings
import json
import time
import traceback
from collections.abc import MutableMapping, Iterator
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any  # Ruff UP035: will migrate away from Dict/List


from .parser_v090 import SonaParserv090
from .ast_nodes import (
    AICompleteStatement,
    AIDebugStatement,
    AIExplainStatement,
    AIOptimizeStatement,
    ReturnValue,
    is_legacy_fs_callable,
    is_native_fs_callable,
    is_python_globals_mapping,
    is_unwrapped_native_fs_callable,
    _reject_filesystem_globals_value,
    _reject_filesystem_globals_arguments,
)
from .ai.cognitive_assistant import CognitiveAssistant


# Import structured error system
from .errors import (
    SonaError,
    SonaSyntaxError,
    SonaImportError,
    SonaNameError,
    SonaTypeError,
    SonaValueError,
    SonaIndexError,
    SonaKeyError,
    SonaDivisionError,
    SourceLocation,
    ErrorCode,
    get_source_line,
    format_error_simple,
)
from .localization import message as localize_message


class SonaInterpreterError(Exception):
    """Base class for Sona interpreter errors (legacy compat)"""

    pass


class SonaRuntimeError(SonaError):
    """Runtime error in Sona interpretation (v0.10.1: extends SonaError)"""

    pass


class BreakException(Exception):
    """Exception for break statement flow control"""

    pass


class ContinueException(Exception):
    """Exception for continue statement flow control"""

    pass


class SonaModule(ModuleType):
    """Module object with a stable Sona-facing representation."""

    def __repr__(self) -> str:
        display = getattr(self, "__sona_display_name__", None)
        if not display:
            display = self.__name__.removeprefix("sona.stdlib.native_")
            display = display.removeprefix("sona.stdlib.")
            display = display.removeprefix("sona.smod.")
        return f"<module '{display}'>"


class SimpleModuleSystem:
    """Simple module system for loading stdlib modules"""

    _SAFE_MODE_DIRECT_FILE_OPERATIONS = {
        "compression": {
            "zip",
            "unzip",
            "gzip",
            "gunzip",
            "tar",
            "untar",
            "list_zip",
            "list_tar",
        },
        "config": {"load"},
        "migration": {
            "create",
            "create_manager",
            "generate_from_model",
            "get_manager",
            "get_pending",
            "get_version",
            "has_pending",
            "is_current",
            "list_migrations",
            "refresh",
            "reset",
            "rollback",
            "rollback_to",
            "run",
            "run_to",
            "status",
            "MigrationManager",
        },
        "sqlite": {
            "backup",
            "connect",
            "create_table",
            "delete",
            "drop_table",
            "execute",
            "execute_many",
            "insert",
            "list_tables",
            "query",
            "query_one",
            "table_exists",
            "update",
            "vacuum",
            "Database",
        },
        "toml": {"load", "dump"},
        "yaml": {"load", "dump"},
    }

    _SAFE_MODE_NATIVE_FILE_OPERATIONS = {
        "csv": {
            "csv_parse_file",
            "csv_write_file",
            "csv_read",
            "csv_write",
            "csv_stream",
        },
        "json": {"json_load", "json_dump"},
    }

    _SAFE_MODE_NATIVE_ENVIRONMENT_OPERATIONS = {
        "env": {
            "env_get",
            "env_get_bool",
            "env_get_int",
            "env_get_float",
            "env_exists",
            "env_has",
            "env_set",
            "env_set_many",
            "env_delete",
            "env_delete_many",
            "env_as_dict",
            "env_keys",
            "env_load_dotenv",
            "env_save_dotenv",
            "env_refresh",
        }
    }

    _SAFE_MODE_DIRECT_NETWORK_OPERATIONS = {
        "ftp": {
            "FTPClient",
            "connect",
            "download_file",
            "upload_file",
            "list_files",
        },
        "dns": {"get_fqdn", "resolve", "resolve_all", "reverse"},
        "http": {
            "get", "post", "put", "patch", "delete", "head", "request",
            "get_json", "post_json", "download", "upload",
        },
        "oauth": {"oauth2_exchange_code", "oauth2_refresh_token"},
        "proxy": {"request", "get_system_proxy"},
        "session": {"Session"},
        "smtp": {"send", "send_html", "send_with_attachment", "send_bulk"},
        "websocket": {"connect"},
    }

    _PRIVATE_STDLIB_MODULES = {
        "intrinsics",
        "native_intrinsics",
        "native_bridge",
    }

    def __init__(self, interpreter, *, project_root: str | Path | None = None):
        self.interpreter = interpreter
        self.loaded_modules = {}
        self.loaded_by_path = {}
        self.import_stack: list[str] = []
        self.project_root = Path(project_root) if project_root else Path.cwd()
        self.modules_path = self.project_root / ".sona_modules"
        self.stdlib_path = Path(__file__).parent / "stdlib"
        self.smod_path = Path(__file__).resolve().parents[1] / "stdlib"
        self.stdlib_namespace = SimpleNamespace()
        self.stdlib_errors = {}
        self._manifest_payload: dict[str, Any] | None = None
        self._manifest_entries: list[dict[str, Any]] | None = None
        self._manifest_by_name: dict[str, dict[str, Any]] | None = None
        self._register_stdlib_root()

    def _register_stdlib_root(self) -> None:
        if "stdlib" in self.interpreter.memory.global_scope:
            return
        self.interpreter.memory.set_variable("stdlib", self.stdlib_namespace, global_scope=True)

    def _expose_native_aliases(self, module_obj, module_name_for_prefix: str) -> None:
        prefix = f"{module_name_for_prefix}_"
        for attr_name in dir(module_obj):
            if not attr_name.startswith(prefix):
                continue
            alias_name = attr_name[len(prefix) :]
            if not hasattr(module_obj, alias_name):
                try:
                    setattr(module_obj, alias_name, getattr(module_obj, attr_name))
                except Exception:
                    # If the module uses unusual descriptors, skip aliasing.
                    pass

    def _wrap_module(self, module_obj, display_name: str):
        guarded_file_operations = self._SAFE_MODE_DIRECT_FILE_OPERATIONS.get(
            display_name, set()
        )
        guarded_network_operations = self._SAFE_MODE_DIRECT_NETWORK_OPERATIONS.get(
            display_name, set()
        )
        if guarded_file_operations or guarded_network_operations:
            # These adapters perform direct Python filesystem operations and
            # cannot honor Safe Mode's project-root handles. Expose only their
            # declared API, and fail closed for path operations while Safe Mode
            # is active. Read the mode at call time so captured functions cannot
            # bypass a later Safe Mode activation.
            from sona.stdlib.errors import StdlibError

            facade = SonaModule(module_obj.__name__)
            facade.__sona_display_name__ = display_name
            facade.__file__ = getattr(module_obj, "__file__", "")
            facade.__package__ = getattr(module_obj, "__package__", "")
            exports = tuple(getattr(module_obj, "__all__", ()))
            facade.__all__ = exports

            if display_name == "migration":
                self._guard_migration_manager_class(module_obj)
            elif display_name == "sqlite":
                self._guard_sqlite_database_classes(module_obj)
            elif display_name == "ftp":
                self._guard_ftp_client_class(module_obj)
            elif display_name == "session":
                self._guard_network_client_class(
                    module_obj, "Session",
                    {"get", "post", "put", "delete"},
                    {"opener"},
                )
            elif display_name == "websocket":
                self._guard_network_client_class(
                    module_obj, "WebSocket", {"send", "receive", "close"}, {"sock"}
                )

            exposed_names = tuple(
                dict.fromkeys(
                    (
                        *exports,
                        *sorted(guarded_file_operations or ()),
                        *sorted(guarded_network_operations),
                    )
                )
            )
            for name in exposed_names:
                function = getattr(module_obj, name)
                if name in guarded_file_operations or name in guarded_network_operations:

                    def guarded(*args, _name=name, _function=function, **kwargs):
                        if self.interpreter.safe_mode:
                            if display_name == "migration":
                                self._raise_safe_mode_migration_error(_name)
                            if display_name == "sqlite":
                                self._raise_safe_mode_sqlite_error(_name)
                            if _name in guarded_network_operations:
                                self._raise_safe_mode_network_error(display_name, _name)
                            target = args[0] if args else next(iter(kwargs.values()), "")
                            suggestion = (
                                "Use config.from_dict for in-memory configuration, "
                                "or run without Safe Mode for config.load."
                                if display_name == "config"
                                else "Use scoped fs APIs or the module's in-memory helpers, "
                                "or run without Safe Mode."
                            )
                            message = (
                                "config.load is unavailable in Safe Mode because it can read unscoped files or environment values"
                                if display_name == "config"
                                else f"file-based {display_name} operation is unavailable in Safe Mode"
                            )
                            raise StdlibError(
                                "SONA-FS-005",
                                message,
                                operation=f"{display_name}.{_name}",
                                target=target,
                                suggestion=suggestion,
                            )
                        return _function(*args, **kwargs)

                    function = guarded
                setattr(facade, name, function)
            return facade

        try:
            setattr(module_obj, "__sona_display_name__", display_name)
            if isinstance(module_obj, ModuleType) and not isinstance(module_obj, SonaModule):
                module_obj.__class__ = SonaModule
        except Exception:
            pass
        return module_obj

    def _raise_safe_mode_migration_error(self, operation: str) -> None:
        from sona.stdlib.errors import StdlibError

        raise StdlibError(
            "SONA-FS-005",
            "migration operations are unavailable in Safe Mode because they can access unscoped files and mutate database state",
            operation=f"migration.{operation}",
            suggestion="Review the project and run migrations without Safe Mode.",
        )

    def _guard_migration_manager_class(self, module_obj) -> None:
        manager_class = getattr(module_obj, "MigrationManager", None)
        if not isinstance(manager_class, type):
            return

        manager_methods = (
            "__init__",
            "create",
            "get_pending",
            "run",
            "rollback",
            "status",
            "reset",
            "refresh",
            "run_to",
            "rollback_to",
            "get_version",
            "has_pending",
            "is_current",
            "generate_from_model",
            "list_migrations",
        )
        guarded_methods = {}
        for method_name in manager_methods:
            original = getattr(manager_class, method_name, None)
            if not callable(original):
                continue

            def guarded_method(
                instance, *args, _name=method_name, _original=original, **kwargs
            ):
                if self.interpreter.safe_mode:
                    self._raise_safe_mode_migration_error(_name)
                return _original(instance, *args, **kwargs)

            guarded_methods[method_name] = guarded_method

        guarded_class = type(
            manager_class.__name__,
            (manager_class,),
            {"__module__": manager_class.__module__, **guarded_methods},
        )
        module_obj.MigrationManager = guarded_class

    def _raise_safe_mode_sqlite_error(self, operation: str) -> None:
        from sona.stdlib.errors import StdlibError

        raise StdlibError(
            "SONA-FS-005",
            "SQLite operations are unavailable in Safe Mode because they can access or modify database files",
            operation=f"sqlite.{operation}",
            suggestion="Use scoped filesystem APIs, or run database operations without Safe Mode.",
        )

    def _guard_sqlite_database_classes(self, module_obj) -> None:
        import sqlite3

        database_class = getattr(module_obj, "Database", None)
        if not isinstance(database_class, type):
            return

        safe_mode_methods = (
            "__init__",
            "query",
            "execute",
            "commit",
            "rollback",
            "close",
            "__enter__",
            "__exit__",
            "execute_many",
            "query_one",
            "begin",
            "transaction",
            "create_table",
            "insert",
            "update",
            "delete",
            "drop_table",
            "table_exists",
            "list_tables",
            "table_info",
            "vacuum",
            "pragma",
            "backup",
            "last_insert_id",
            "row_count",
            "execute_script",
        )

        class GuardedSqliteObject:
            __slots__ = ("_target",)

            def __init__(proxy, target):
                object.__setattr__(proxy, "_target", target)

            def __getattr__(proxy, name):
                value = getattr(object.__getattribute__(proxy, "_target"), name)
                if not callable(value):
                    return value

                def guarded(*args, **kwargs):
                    if self.interpreter.safe_mode:
                        self._raise_safe_mode_sqlite_error(name)
                    result = value(*args, **kwargs)
                    if isinstance(result, (sqlite3.Connection, sqlite3.Cursor)):
                        return GuardedSqliteObject(result)
                    return result

                return guarded

            def __setattr__(proxy, name, value):
                if name.startswith("_"):
                    object.__setattr__(proxy, name, value)
                    return
                if self.interpreter.safe_mode:
                    self._raise_safe_mode_sqlite_error(name)
                setattr(object.__getattribute__(proxy, "_target"), name, value)

        original_getattribute = database_class.__getattribute__
        original_setattr = database_class.__setattr__

        def guarded_getattribute(instance, name):
            value = original_getattribute(instance, name)
            if name == "conn" and isinstance(value, (sqlite3.Connection, sqlite3.Cursor)):
                return GuardedSqliteObject(value)
            return value

        def guarded_setattr(instance, name, value):
            if name == "conn" and self.interpreter.safe_mode:
                self._raise_safe_mode_sqlite_error("connection")
            return original_setattr(instance, name, value)

        guarded_methods = {
            "__getattribute__": guarded_getattribute,
            "__setattr__": guarded_setattr,
        }
        for method_name in safe_mode_methods:
            original = getattr(database_class, method_name, None)
            if not callable(original):
                continue

            def guarded_method(
                instance, *args, _name=method_name, _original=original, **kwargs
            ):
                if self.interpreter.safe_mode:
                    self._raise_safe_mode_sqlite_error(_name)
                return _original(instance, *args, **kwargs)

            guarded_methods[method_name] = guarded_method

        guarded_database_class = type(
            database_class.__name__,
            (database_class,),
            {"__module__": database_class.__module__, **guarded_methods},
        )
        module_obj.Database = guarded_database_class

        transaction_class = getattr(module_obj, "_Transaction", None)
        if isinstance(transaction_class, type):
            transaction_methods = {}
            for method_name in ("__init__", "__enter__", "__exit__"):
                original = getattr(transaction_class, method_name, None)
                if not callable(original):
                    continue

                def guarded_transaction_method(
                    instance, *args, _name=method_name, _original=original, **kwargs
                ):
                    if self.interpreter.safe_mode:
                        self._raise_safe_mode_sqlite_error(_name)
                    return _original(instance, *args, **kwargs)

                transaction_methods[method_name] = guarded_transaction_method

            module_obj._Transaction = type(
                transaction_class.__name__,
                (transaction_class,),
                {"__module__": transaction_class.__module__, **transaction_methods},
            )

    def _raise_safe_mode_network_error(self, module_name: str, operation: str) -> None:
        from sona.stdlib.errors import StdlibError

        raise StdlibError(
            "SONA-HTTP-005",
            "network operation is unavailable in Safe Mode",
            operation=f"{module_name}.{operation}",
            suggestion="Use an explicitly authorized non-Safe-Mode run for network access.",
        )

    def _guard_ftp_client_class(self, module_obj) -> None:
        client_class = getattr(module_obj, "FTPClient", None)
        if not isinstance(client_class, type):
            return

        import socket

        class GuardedNetworkObject:
            __slots__ = ("_target", "_operation")

            def __init__(proxy, target, operation):
                object.__setattr__(proxy, "_target", target)
                object.__setattr__(proxy, "_operation", operation)

            def __getattribute__(proxy, name):
                if name in {"_target", "_operation"}:
                    raise AttributeError(name)
                return object.__getattribute__(proxy, name)

            def __getattr__(proxy, name):
                if name.startswith("_"):
                    raise AttributeError(name)
                target = object.__getattribute__(proxy, "_target")
                operation = object.__getattribute__(proxy, "_operation")
                value = getattr(target, name)
                if callable(value):

                    def guarded(*args, **kwargs):
                        if self.interpreter.safe_mode:
                            self._raise_safe_mode_network_error("ftp", name)
                        result = value(*args, **kwargs)
                        if isinstance(result, socket.socket) or any(
                            callable(getattr(result, method, None))
                            for method in ("read", "write")
                        ):
                            return GuardedNetworkObject(result, f"{operation}.{name}")
                        return result

                    return guarded
                if isinstance(value, socket.socket):
                    return GuardedNetworkObject(value, f"{operation}.{name}")
                return value

            def __setattr__(proxy, name, value):
                if name.startswith("_"):
                    raise AttributeError(name)
                if self.interpreter.safe_mode:
                    self._raise_safe_mode_network_error("ftp", name)
                setattr(object.__getattribute__(proxy, "_target"), name, value)

        original_getattribute = client_class.__getattribute__

        def guarded_getattribute(instance, name):
            value = original_getattribute(instance, name)
            if name == "ftp":
                return GuardedNetworkObject(value, "ftp.connection")
            return value

        client_class.__getattribute__ = guarded_getattribute
        for method_name in (
            "__init__",
            "list",
            "upload",
            "download",
            "delete",
            "mkdir",
            "rmdir",
            "cwd",
            "pwd",
            "close",
        ):
            original = getattr(client_class, method_name, None)
            if not callable(original):
                continue

            def guarded_method(
                instance, *args, _name=method_name, _original=original, **kwargs
            ):
                if self.interpreter.safe_mode:
                    self._raise_safe_mode_network_error("ftp", _name)
                return _original(instance, *args, **kwargs)

            setattr(client_class, method_name, guarded_method)

    def _guard_network_client_class(
        self, module_obj, class_name: str, guarded_names: set[str], wrapped_attributes: set[str]
    ) -> None:
        client_class = getattr(module_obj, class_name, None)
        if not isinstance(client_class, type):
            return

        import socket
        module_name = module_obj.__name__.removeprefix("sona.stdlib.")

        class GuardedNetworkObject:
            __slots__ = ("_target", "_operation")

            def __init__(proxy, target, operation):
                object.__setattr__(proxy, "_target", target)
                object.__setattr__(proxy, "_operation", operation)

            def __getattribute__(proxy, name):
                if name in {"_target", "_operation"}:
                    raise AttributeError(name)
                return object.__getattribute__(proxy, name)

            def __getattr__(proxy, name):
                if name.startswith("_"):
                    raise AttributeError(name)
                target = object.__getattribute__(proxy, "_target")
                operation = object.__getattribute__(proxy, "_operation")
                value = getattr(target, name)
                if callable(value):

                    def guarded(*args, **kwargs):
                        if self.interpreter.safe_mode:
                            self._raise_safe_mode_network_error(
                                module_name, name
                            )
                        result = value(*args, **kwargs)
                        if isinstance(result, socket.socket) or any(
                            callable(getattr(result, method, None))
                            for method in ("read", "write")
                        ):
                            return GuardedNetworkObject(result, f"{operation}.{name}")
                        return result

                    return guarded
                if isinstance(value, socket.socket):
                    return GuardedNetworkObject(value, f"{operation}.{name}")
                return value

            def __setattr__(proxy, name, value):
                if name.startswith("_"):
                    raise AttributeError(name)
                if self.interpreter.safe_mode:
                    self._raise_safe_mode_network_error(
                        module_obj.__sona_display_name__, name
                    )
                setattr(object.__getattribute__(proxy, "_target"), name, value)

        original_getattribute = client_class.__getattribute__

        def guarded_getattribute(instance, name):
            value = original_getattribute(instance, name)
            if name in wrapped_attributes and value is not None:
                return GuardedNetworkObject(
                    value, f"{module_name}.{name}"
                )
            return value

        client_class.__getattribute__ = guarded_getattribute
        for method_name in guarded_names:
            original = getattr(client_class, method_name, None)
            if not callable(original):
                continue

            def guarded_method(
                instance, *args, _name=method_name, _original=original, **kwargs
            ):
                if self.interpreter.safe_mode:
                    self._raise_safe_mode_network_error(
                        module_name, _name
                    )
                return _original(instance, *args, **kwargs)

            setattr(client_class, method_name, guarded_method)

    def _attach_cognitive_metadata(self, module_obj) -> None:
        monitor = getattr(self.interpreter, "cognitive_monitor", None)
        if not monitor:
            return
        try:
            setattr(module_obj, "__sona_profile__", monitor.profile)
            setattr(
                module_obj,
                "__sona_intent__",
                monitor.intent_stack[-1] if monitor.intent_stack else None,
            )
            setattr(module_obj, "__sona_decisions__", monitor.decision_log[-5:])
        except Exception:
            pass

    def _load_module_from_file(
        self, module_id: str, module_file: Path, *, native_prefix: str | None = None
    ):
        if not module_file.exists():
            raise SonaImportError(f"Module file not found: {module_file}", module_name=module_id)

        import importlib.util

        spec = importlib.util.spec_from_file_location(module_id, module_file)
        if not spec or not spec.loader:
            raise SonaImportError(
                f"Could not load module spec for {module_id}", module_name=module_id
            )

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        if native_prefix:
            self._expose_native_aliases(module, native_prefix)

        self._attach_cognitive_metadata(module)
        display_name = native_prefix or module_id.removeprefix("sona.stdlib.native_").removeprefix(
            "sona.stdlib."
        )
        return self._wrap_module(module, display_name)

    def _resolve_smod_path(self, module_path: str) -> Path:
        if not module_path or any(
            part in {"", ".", ".."} for part in module_path.replace("\\", "/").split("/")
        ):
            raise SonaImportError("Invalid module path", module_name=module_path)
        if "/" in module_path or "\\" in module_path or ":" in module_path:
            raise SonaImportError("Invalid module path", module_name=module_path)
        parts = module_path.split(".")
        # Prefer project-local installed packages first.
        local = self.modules_path.joinpath(*parts).with_suffix(".smod")
        if local.exists():
            return self._confined_module_path(local, self.modules_path, module_path)
        local_pkg = self.modules_path.joinpath(*parts) / "__init__.smod"
        if local_pkg.exists():
            return self._confined_module_path(local_pkg, self.modules_path, module_path)

        candidate = self.smod_path.joinpath(*parts).with_suffix(".smod")
        return self._confined_module_path(candidate, self.smod_path, module_path)

    @staticmethod
    def _confined_module_path(candidate: Path, root: Path, module_path: str) -> Path:
        """Resolve symlinks while keeping module files inside their allowed root."""
        try:
            resolved_root = root.resolve()
            resolved = candidate.resolve()
            resolved.relative_to(resolved_root)
        except (OSError, ValueError) as error:
            raise SonaImportError(
                f"Invalid module path outside the allowed root: {module_path}",
                module_name=module_path,
            ) from error
        return resolved

    def _load_smod_module(
        self,
        module_path: str,
        module_file: Path,
        *,
        allow_missing_native: bool = False,
        native_mode: str = "default",
    ):
        if not module_file.exists():
            raise SonaImportError(f"Module file not found: {module_file}", module_name=module_path)

        from .stdlib.native_bridge import NativeBridge

        module_name = module_path.split(".")[-1]
        raw_source = module_file.read_text(encoding="utf-8-sig")
        source_lines = []
        for line in raw_source.splitlines():
            if line.lstrip().startswith("#"):
                continue
            source_lines.append(line)
        source = "\n".join(source_lines)

        original_globals = self.interpreter.memory.global_scope
        original_global_consts = self.interpreter.memory.global_consts
        original_global_const_spans = self.interpreter.memory.global_const_spans
        original_functions = self.interpreter.functions
        builtin_names = set(getattr(self.interpreter, "_builtin_names", ()))
        module_globals = BindingFrame(
            {name: original_globals[name] for name in builtin_names if name in original_globals}
        )
        module_consts = {name for name in original_global_consts if name in builtin_names}
        module_const_spans = {
            name: span
            for name, span in original_global_const_spans.items()
            if name in builtin_names
        }

        class _NullNativeBridge:
            def __getattr__(self, name: str):
                raise AttributeError(name)

        if native_mode == "none":
            native_bridge = _NullNativeBridge()
        else:
            native_module_name = "intrinsics" if native_mode == "intrinsic" else module_name
            try:
                native_bridge = NativeBridge(
                    native_module_name,
                    interpreter=self.interpreter,
                )
            except Exception:
                if allow_missing_native:
                    native_bridge = _NullNativeBridge()
                else:
                    raise

        module_globals["__native__"] = native_bridge
        self._expose_native_intrinsics(
            module_globals,
            native_bridge,
            module_name,
        )

        previous_context = getattr(self.interpreter, "_module_context", None)
        self.interpreter.memory.global_scope = module_globals
        self.interpreter.memory.global_consts = module_consts
        self.interpreter.memory.global_const_spans = module_const_spans
        self.interpreter.functions = {}
        self.interpreter._module_context = module_globals

        try:
            self.interpreter._execute_sona_code(source, filename=str(module_file))
        finally:
            self.interpreter._module_context = previous_context
            self.interpreter.memory.global_scope = original_globals
            self.interpreter.memory.global_consts = original_global_consts
            self.interpreter.memory.global_const_spans = original_global_const_spans
            self.interpreter.functions = original_functions

        exports = {
            name: value
            for name, value in module_globals.items()
            if name not in original_globals or original_globals[name] is not value
        }
        exports = {name: value for name, value in exports.items() if not name.startswith("__")}

        module = SonaModule(f"sona.smod.{module_path}")
        module.__sona_display_name__ = module_path
        for name, value in exports.items():
            setattr(module, name, value)

        def _module_getattr(attr_name: str, _bridge=native_bridge):
            if module_name == "fs" and attr_name.startswith("_"):
                return _bridge._deny_unbound_fs_attribute(attr_name)
            try:
                return getattr(_bridge, attr_name)
            except AttributeError as exc:
                raise AttributeError(attr_name) from exc

        setattr(module, "__getattr__", _module_getattr)
        return module

    def _expose_native_intrinsics(
        self,
        module_globals: dict[str, Any],
        native_bridge,
        module_name: str,
    ) -> None:
        """Expose native runtime primitives as normal `.smod` globals.

        This keeps modules bridge-free at the language surface: `.smod` code can
        call `string_upper(...)` or `fs_read(...)` directly instead of reaching
        through `__native__`.
        """
        native_module = getattr(native_bridge, "_native", None)
        if native_module is None:
            return

        providers = []
        factory = getattr(native_module, "build_native_bridge", None)
        if callable(factory):
            try:
                providers.append(factory(self.interpreter))
            except Exception:
                pass
        # The filesystem's legacy native module contains raw helpers which do
        # not consult the interpreter-bound capability context. The fs.smod
        # surface must be backed only by its context-bound provider; ordinary
        # non-Safe-Mode compatibility fallback remains available through
        # NativeBridge's module proxy.
        if module_name != "fs":
            providers.append(native_module)

        for provider in providers:
            for attr_name in dir(provider):
                if attr_name.startswith("_"):
                    continue
                try:
                    value = getattr(provider, attr_name)
                except Exception:
                    continue
                if (
                    module_name in self._SAFE_MODE_NATIVE_FILE_OPERATIONS
                    and attr_name in self._SAFE_MODE_NATIVE_FILE_OPERATIONS[module_name]
                    and callable(value)
                ):
                    value = self._guard_safe_mode_native_file_operation(
                        module_name, attr_name, value
                    )
                elif (
                    module_name in self._SAFE_MODE_NATIVE_ENVIRONMENT_OPERATIONS
                    and attr_name
                    in self._SAFE_MODE_NATIVE_ENVIRONMENT_OPERATIONS[module_name]
                    and callable(value)
                ):
                    value = self._guard_safe_mode_environment_operation(
                        module_name, attr_name, value
                    )
                module_globals.setdefault(attr_name, value)
                if not attr_name.startswith(f"{module_name}_"):
                    module_globals.setdefault(f"{module_name}_{attr_name}", value)

    def _guard_safe_mode_native_file_operation(self, module_name, name, function):
        from sona.stdlib.errors import StdlibError

        def guarded(*args, **kwargs):
            if self.interpreter.safe_mode:
                target = args[0] if args else next(iter(kwargs.values()), "")
                raise StdlibError(
                    "SONA-FS-005",
                    f"file-based {module_name} operation is unavailable in Safe Mode",
                    operation=f"{module_name}.{name.removeprefix(module_name + '_')}",
                    target=target,
                    suggestion=(
                        "Use scoped fs APIs with in-memory parsing/formatting, "
                        "or run without Safe Mode."
                    ),
                )
            return function(*args, **kwargs)

        guarded.__name__ = getattr(function, "__name__", name)
        guarded.__doc__ = getattr(function, "__doc__", None)
        return guarded

    def _guard_safe_mode_environment_operation(self, module_name, name, function):
        from sona.stdlib.errors import StdlibError

        def guarded(*args, **kwargs):
            if self.interpreter.safe_mode:
                raise StdlibError(
                    "SONA-ENV-005",
                    "environment access is unavailable in Safe Mode",
                    operation=f"{module_name}.{name.removeprefix(module_name + '_')}",
                    suggestion=(
                        "Run without Safe Mode or pass required non-secret values explicitly."
                    ),
                )
            return function(*args, **kwargs)

        guarded.__name__ = getattr(function, "__name__", name)
        guarded.__doc__ = getattr(function, "__doc__", None)
        return guarded

    def _load_module(self, module_path: str, *, force_smod: bool = False):
        if self._is_private_stdlib_module(module_path):
            raise SonaImportError(
                f"Module '{module_path}' is private and cannot be imported", module_name=module_path
            )

        if module_path in self.loaded_by_path:
            return self.loaded_by_path[module_path]
        if module_path in self.import_stack:
            trace = " -> ".join([*self.import_stack, module_path])
            raise SonaImportError(f"Circular import detected: {trace}", module_name=module_path)
        self.import_stack.append(module_path)

        try:
            parts = module_path.split(".")
            smod_file = self._resolve_smod_path(module_path)
            metadata = self._module_metadata(module_path)
            source = metadata.get("source", "") if metadata else ""

            if source == "sona":
                module = self._load_smod_module(
                    module_path,
                    smod_file,
                    allow_missing_native=True,
                    native_mode="none",
                )
            elif source == "sona+intrinsic":
                module = self._load_smod_module(
                    module_path,
                    smod_file,
                    allow_missing_native=False,
                    native_mode="intrinsic",
                )
            elif module_path.startswith("native_"):
                module_file = self.stdlib_path / f"{module_path}.py"
                module = self._load_module_from_file(f"sona.stdlib.{module_path}", module_file)
            elif force_smod:
                allow_missing_native = False
                try:
                    allow_missing_native = smod_file.is_relative_to(self.modules_path)
                except Exception:
                    allow_missing_native = str(smod_file).startswith(str(self.modules_path))
                module = self._load_smod_module(
                    module_path,
                    smod_file,
                    allow_missing_native=allow_missing_native,
                )
            elif smod_file.exists():
                allow_missing_native = False
                try:
                    allow_missing_native = smod_file.is_relative_to(self.modules_path)
                except Exception:
                    allow_missing_native = str(smod_file).startswith(str(self.modules_path))
                module = self._load_smod_module(
                    module_path,
                    smod_file,
                    allow_missing_native=allow_missing_native,
                )
            elif len(parts) > 1:
                module_file = self.stdlib_path.joinpath(*parts).with_suffix(".py")
                module = self._load_module_from_file(f"sona.stdlib.{module_path}", module_file)
            else:
                native_module_path = self.stdlib_path / f"native_{module_path}.py"
                if native_module_path.exists():
                    module = self._load_module_from_file(
                        f"sona.stdlib.native_{module_path}",
                        native_module_path,
                        native_prefix=module_path,
                    )
                else:
                    regular_module_path = self.stdlib_path / f"{module_path}.py"
                    module = self._load_module_from_file(
                        f"sona.stdlib.{module_path}", regular_module_path
                    )

            self.loaded_by_path[module_path] = module
            return module
        except SonaImportError:
            raise
        except SonaSyntaxError as error:
            if error.diagnostic.diagnostic_id == "SONA-PARSE-099":
                raise
            raise SonaImportError(
                f"Invalid module syntax in '{module_path}'",
                module_name=module_path,
                location=error.location,
                suggestion="Correct the module syntax and import it again.",
            ) from error
        except SonaRuntimeError as error:
            raise SonaImportError(
                f"Invalid module runtime behavior in '{module_path}': {error.diagnostic.message}",
                module_name=module_path,
                location=error.location,
                suggestion="Correct the module initialization failure and import it again.",
            ) from error
        finally:
            if self.import_stack and self.import_stack[-1] == module_path:
                self.import_stack.pop()

    def _register_stdlib_namespace(self, module_path: str, module_obj) -> None:
        parts = module_path.split(".")
        root: Any = self.stdlib_namespace

        for part in parts[:-1]:
            child = getattr(root, part, None)
            if child is None:
                child = SimpleNamespace()
                setattr(root, part, child)
            root = child

        final_name = parts[-1]
        existing = getattr(root, final_name, None)
        if isinstance(existing, SimpleNamespace) and isinstance(module_obj, ModuleType):
            for key, value in existing.__dict__.items():
                setattr(module_obj, key, value)
        if isinstance(root, ModuleType):
            submodules = getattr(root, "__sona_submodules__", None)
            if submodules is None:
                submodules = {}
                setattr(root, "__sona_submodules__", submodules)
            submodules[final_name] = module_obj
        else:
            setattr(root, final_name, module_obj)

    def _expose_global_module(self, module_name: str, module_obj, *, force: bool = False) -> bool:
        if not force:
            if "." in module_name:
                return False
            if module_name in self.interpreter.memory.global_scope:
                return False

        self.interpreter.memory.set_variable(module_name, module_obj, global_scope=True)
        self.interpreter.modules[module_name] = module_obj
        return True

    def _is_private_stdlib_module(self, module_path: str) -> bool:
        if module_path in self._PRIVATE_STDLIB_MODULES:
            return True
        if module_path.startswith("native_"):
            return True
        return False

    @staticmethod
    def _normalize_manifest_entry(entry: Any) -> dict[str, Any] | None:
        if isinstance(entry, str):
            return {
                "name": entry,
                "source": "legacy",
                "stability": "preview" if entry.startswith("native_") else "stable",
            }
        if isinstance(entry, dict) and isinstance(entry.get("name"), str):
            normalized = dict(entry)
            normalized.setdefault("source", "legacy")
            normalized.setdefault("stability", "preview")
            return normalized
        return None

    def _load_manifest_payload(self) -> dict[str, Any]:
        manifest_path = self.stdlib_path / "MANIFEST.json"
        if self._manifest_payload is not None:
            return self._manifest_payload
        if not manifest_path.exists():
            raise SonaImportError(
                "Invalid Sona installation: stdlib manifest is missing",
                module_name="stdlib",
            )
        try:
            self._manifest_payload = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise SonaImportError(
                "Invalid Sona installation: stdlib manifest is unreadable or corrupt",
                module_name="stdlib",
            ) from error
        return self._manifest_payload

    def _manifest_module_entries(self) -> list[dict[str, Any]]:
        if self._manifest_entries is not None:
            return self._manifest_entries
        payload = self._load_manifest_payload()
        modules = payload.get("modules", [])
        entries: list[dict[str, Any]] = []
        if isinstance(modules, list):
            for entry in modules:
                normalized = self._normalize_manifest_entry(entry)
                if normalized:
                    entries.append(normalized)
        self._manifest_entries = entries
        self._manifest_by_name = {entry["name"]: entry for entry in entries}
        return entries

    def _module_metadata(self, module_path: str) -> dict[str, Any]:
        if self._manifest_by_name is None:
            self._manifest_module_entries()
        return (self._manifest_by_name or {}).get(module_path, {})

    def _load_manifest_modules(self) -> list[str]:
        entries = self._manifest_module_entries()
        modules: list[str] = []
        for entry in entries:
            name = entry["name"]
            if self._is_private_stdlib_module(name):
                continue
            source = entry.get("source")
            stability = entry.get("stability")
            preload = entry.get("preload")
            if preload is False:
                continue
            if source in {"sona", "sona+intrinsic"} or stability == "stable" or preload is True:
                modules.append(name)
        return modules

    def _scan_stdlib_modules(self) -> list[str]:
        modules: list[str] = []
        if not self.stdlib_path.exists():
            return modules
        for path in self.stdlib_path.rglob("*.py"):
            if path.name == "__init__.py":
                continue
            rel = path.relative_to(self.stdlib_path)
            if "__pycache__" in rel.parts:
                continue
            module_name = ".".join(rel.with_suffix("").parts)
            if self._is_private_stdlib_module(module_name):
                continue
            modules.append(module_name)
        return modules

    def _sorted_stdlib_modules(self, modules: list[str]) -> list[str]:
        unique: list[str] = []
        seen: set[str] = set()
        for name in modules:
            if name in seen:
                continue
            seen.add(name)
            unique.append(name)
        unique.sort(key=lambda name: name.count("."))
        return unique

    def load_stdlib_modules(self) -> dict[str, Any]:
        modules = self._load_manifest_modules()
        if not modules:
            modules = self._scan_stdlib_modules()
        modules = self._sorted_stdlib_modules(modules)

        loaded: list[str] = []
        errors: dict[str, str] = {}

        for module_path in modules:
            try:
                module_obj = self._load_module(module_path)
            except Exception as exc:
                errors[module_path] = str(exc)
                continue

            self.loaded_modules.setdefault(module_path, module_obj)
            self._register_stdlib_namespace(module_path, module_obj)
            self._expose_global_module(module_path, module_obj, force=False)
            loaded.append(module_path)

        self.stdlib_errors = errors
        return {"loaded": loaded, "errors": errors}

    def import_module(self, module_path: str, alias: str | None = None):
        """Import a module and make it available in the interpreter

        Supports nested namespaces like 'collection.list':
        - collection.list -> sona/stdlib/collection/list.py
        - http -> sona/stdlib/http.py or native_http.py
        """
        force_smod = False
        if module_path.endswith(".smod"):
            module_path = module_path[:-5]
            force_smod = True

        if self._is_private_stdlib_module(module_path):
            raise SonaImportError(
                f"Module '{module_path}' is private and cannot be imported", module_name=module_path
            )

        module_name = alias if alias else module_path

        module_obj = self.loaded_by_path.get(module_path)
        if not module_obj:
            module_obj = self.loaded_modules.get(module_path)
        if not module_obj:
            module_obj = self._load_module(module_path, force_smod=force_smod)

        self.loaded_modules[module_name] = module_obj
        self.loaded_by_path[module_path] = module_obj
        self.loaded_modules.setdefault(module_path, module_obj)

        self._register_stdlib_namespace(module_path, module_obj)
        self._expose_global_module(module_name, module_obj, force=True)
        return module_obj


@dataclass
class BindingRecord:
    value: Any
    is_const: bool = False
    definition_span: Any = None


class BindingFrame(MutableMapping[str, Any]):
    """Compatibility mapping backed by first-class binding records."""

    def __init__(self, initial: dict[str, Any] | None = None):
        self._bindings: dict[str, BindingRecord] = {}
        for name, value in (initial or {}).items():
            self._bindings[name] = BindingRecord(value)

    def __getitem__(self, key: str) -> Any:
        return self._bindings[key].value

    def __setitem__(self, key: str, value: Any) -> None:
        record = self._bindings.get(key)
        if record is None:
            self._bindings[key] = BindingRecord(value)
        else:
            record.value = value

    def __delitem__(self, key: str) -> None:
        del self._bindings[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._bindings)

    def __len__(self) -> int:
        return len(self._bindings)

    def declare(
        self, name: str, value: Any, *, is_const: bool = False, definition_span: Any = None
    ) -> None:
        self._bindings[name] = BindingRecord(value, is_const, definition_span)

    def record(self, name: str) -> BindingRecord | None:
        return self._bindings.get(name)

    def clone(self) -> "BindingFrame":
        frame = BindingFrame()
        frame._bindings = {
            name: BindingRecord(record.value, record.is_const, record.definition_span)
            for name, record in self._bindings.items()
        }
        return frame


class SonaMemoryManager:
    """Manages memory and variable scoping for Sona interpreter"""

    def __init__(self):
        self.global_scope = BindingFrame()
        self.local_scopes: list[BindingFrame] = []
        self.call_stack = []
        self.global_consts: set[str] = set()
        self.local_const_scopes: list[set[str]] = []
        self.global_const_spans: dict[str, Any] = {}
        self.local_const_spans: list[dict[str, Any]] = []

    def push_scope(self, scope_name: str = "local"):
        """Push a new local scope"""
        self.local_scopes.append(BindingFrame())
        self.local_const_scopes.append(set())
        self.local_const_spans.append({})
        self.call_stack.append(scope_name)

    def push_frame(self, frame: BindingFrame, scope_name: str) -> None:
        """Temporarily activate a persistent lexical frame."""
        self.local_scopes.append(frame)
        const_names = {
            name
            for name in frame
            if (frame.record(name) is not None and frame.record(name).is_const)
        }
        self.local_const_scopes.append(const_names)
        self.local_const_spans.append(
            {name: frame.record(name).definition_span for name in const_names}
        )
        self.call_stack.append(scope_name)

    def pop_scope(self):
        """Pop the current local scope"""
        if self.local_scopes:
            self.local_scopes.pop()
            self.local_const_scopes.pop()
            self.local_const_spans.pop()
            self.call_stack.pop()

    def declare_variable(
        self, name: str, value: Any, *, is_const: bool = False, definition_span: Any = None
    ):
        """Declare a binding in the current frame and retain const metadata."""
        if self.local_scopes:
            self.local_scopes[-1].declare(
                name, value, is_const=is_const, definition_span=definition_span
            )
            if is_const:
                self.local_const_scopes[-1].add(name)
                self.local_const_spans[-1][name] = definition_span
        else:
            self.global_scope.declare(
                name, value, is_const=is_const, definition_span=definition_span
            )
            if is_const:
                self.global_consts.add(name)
                self.global_const_spans[name] = definition_span

    def set_variable(
        self, name: str, value: Any, global_scope: bool = False, assignment_span: Any = None
    ):
        """Set a variable in the appropriate scope"""
        if global_scope or not self.local_scopes:
            record = self.global_scope.record(name)
            if (record and record.is_const) or name in self.global_consts:
                raise SonaRuntimeError(
                    f"Cannot reassign const binding '{name}' (SONA-SEM-001).",
                    code=ErrorCode.VALUE_ERROR,
                    location=SourceLocation(
                        file=getattr(assignment_span, "file", "<unknown>"),
                        line=getattr(assignment_span, "start_line", 1),
                        column=getattr(assignment_span, "start_column", 1),
                    ),
                    suggestion="Declare a mutable value with let if reassignment is required.",
                    diagnostic_id="SONA-SEM-001",
                )
            self.global_scope[name] = value
            return

        # Assignment updates the nearest existing lexical binding. This matters
        # for loops inside functions: accumulator variables declared before a
        # loop must be updated, not shadowed in the loop scope.
        for index in range(len(self.local_scopes) - 1, -1, -1):
            scope = self.local_scopes[index]
            if name in scope:
                record = scope.record(name)
                if (record and record.is_const) or name in self.local_const_scopes[index]:
                    raise SonaRuntimeError(
                        f"Cannot reassign const binding '{name}' (SONA-SEM-001).",
                        code=ErrorCode.VALUE_ERROR,
                        location=SourceLocation(
                            file=getattr(assignment_span, "file", "<unknown>"),
                            line=getattr(assignment_span, "start_line", 1),
                            column=getattr(assignment_span, "start_column", 1),
                        ),
                        suggestion="Declare a mutable value with let if reassignment is required.",
                        diagnostic_id="SONA-SEM-001",
                    )
                scope[name] = value
                return

        if name in self.global_scope:
            record = self.global_scope.record(name)
            if (record and record.is_const) or name in self.global_consts:
                raise SonaRuntimeError(
                    f"Cannot reassign const binding '{name}' (SONA-SEM-001).",
                    code=ErrorCode.VALUE_ERROR,
                    location=SourceLocation(
                        file=getattr(assignment_span, "file", "<unknown>"),
                        line=getattr(assignment_span, "start_line", 1),
                        column=getattr(assignment_span, "start_column", 1),
                    ),
                    suggestion="Declare a mutable value with let if reassignment is required.",
                    diagnostic_id="SONA-SEM-001",
                )
            self.global_scope[name] = value
            return

        self.local_scopes[-1][name] = value

    def set_local_variable(self, name: str, value: Any):
        """Set a variable in the current local scope without outer-scope rebinding."""
        if not self.local_scopes:
            self.global_scope[name] = value
            return
        self.local_scopes[-1][name] = value

    def get_variable(self, name: str) -> Any:
        """Get a variable from the appropriate scope"""
        # Check local scopes first (most recent first)
        for scope in reversed(self.local_scopes):
            if name in scope:
                return scope[name]

        # Check global scope
        if name in self.global_scope:
            return self.global_scope[name]

        raise NameError(f"Variable '{name}' is not defined")

    def has_variable(self, name: str) -> bool:
        """Check if a variable exists in any scope"""
        try:
            self.get_variable(name)
            return True
        except NameError:
            return False


class CognitiveMonitor:
    """Lightweight cognitive runtime used by cognitive_* statements and helpers."""

    def __init__(self, interpreter, assistant=None):
        self.interpreter = interpreter
        self.assistant = assistant
        self.working_memory: dict[str, Any] = {}
        self.focus_sessions: list[dict[str, Any]] = []
        self.last_analysis: dict[str, Any] | None = None
        self.intent_stack: list[dict[str, Any]] = []
        self.scope_stack: list[dict[str, Any]] = []
        self.decision_log: list[dict[str, Any]] = []
        self.trace_enabled: bool = False
        self.trace_log: list[dict[str, Any]] = []
        self.lint_warnings: list[dict[str, Any]] = []
        self.profile: str | None = None
        self.last_attention_alerts: list[str] = []

    def _basic_analysis(self, task: str, context: str) -> dict[str, Any]:
        """Deterministic fallback cognitive load analysis (no AI required)."""
        context_text = str(context or "")
        length = len(context_text)
        if length < 200:
            load = "low"
        elif length < 800:
            load = "medium"
        else:
            load = "high"

        suggestions: list[str] = []
        if load != "low":
            suggestions.append("Break work into smaller steps")
        if load == "high":
            suggestions.append("Schedule a short break and resume with a plan")

        return {
            "task": task or "",
            "cognitive_load": load,
            "context_preview": context_text[:160],
            "suggestions": suggestions,
        }

    def check_cognitive_load(self, params: dict[str, Any]) -> dict[str, Any]:
        """Analyze current cognitive load using the assistant when available."""
        task = str(params.get("task") or params.get("arg0") or "")
        context = params.get("context") or params.get("code") or params.get("arg1") or ""

        if (
            os.getenv("SONA_COGNITIVE_AI") == "1"
            and self.assistant
            and hasattr(self.assistant, "analyze_working_memory")
        ):
            try:
                analysis = self.assistant.analyze_working_memory(task, str(context))
            except Exception:
                analysis = self._basic_analysis(task, str(context))
        else:
            analysis = self._basic_analysis(task, str(context))

        # Intent drift heuristic
        intent = self.intent_stack[-1] if self.intent_stack else {}
        goal = str(intent.get("goal") or intent.get("intent") or intent.get("arg0") or "")
        drift_score = self._compute_intent_overlap(goal, str(task or context))
        analysis["intent_goal"] = goal
        analysis["intent_drift_score"] = drift_score
        analysis["intent_drift"] = drift_score < 0.4 if goal else False
        analysis["confidence"] = "high" if analysis["cognitive_load"] == "low" else "medium"
        analysis["attention_alerts"] = self._attention_alerts(analysis["cognitive_load"])

        self.last_analysis = analysis
        self._record_trace("cognitive_check", analysis)
        return analysis

    def configure_focus_mode(self, params: dict[str, Any]) -> dict[str, Any]:
        """Configure or check focus mode settings."""
        action = params.get("action", "start")
        description = str(params.get("task") or params.get("mode") or params.get("arg0") or "focus")
        minutes = params.get("minutes") or params.get("duration") or params.get("arg1") or 25
        try:
            minutes = int(minutes)
        except Exception:
            minutes = 25

        if action == "status":
            return {
                "status": "ok",
                "active_sessions": len(self.focus_sessions),
                "last_session": self.focus_sessions[-1] if self.focus_sessions else None,
            }

        session = {
            "description": description,
            "minutes": minutes,
            "state": "active",
            "started_at": time.time(),
        }
        self.focus_sessions.append(session)
        self._record_trace("focus_mode", {"description": description, "minutes": minutes})
        return {
            "status": "ok",
            "message": f"Focus mode started for {minutes} minutes",
            "session": session,
        }

    def manage_working_memory(self, params: dict[str, Any]) -> dict[str, Any]:
        """Handle working_memory(...) operations."""
        positional_action = str(params.get("arg0") or "").lower()
        known_actions = {"store", "remember", "recall", "get", "clear", "status"}
        if not params:
            action = "status"
            positional_offset = 0
        elif params.get("action") is not None:
            action = str(params.get("action")).lower()
            positional_offset = 0
        elif positional_action in known_actions:
            action = positional_action
            positional_offset = 1
        else:
            action = "store"
            positional_offset = 0

        key = params.get("key") or params.get("name") or params.get(f"arg{positional_offset}")
        if "value" in params:
            value = params.get("value")
        else:
            value = params.get(f"arg{positional_offset + 1}")

        if action in ("store", "remember"):
            if key is None:
                return {"status": "error", "message": "working_memory: key is required for store"}
            self.working_memory[str(key)] = value
            return {"status": "ok", "stored": True, "key": key, "value": value}

        if action in ("recall", "get"):
            if key is None:
                return {"status": "error", "message": "working_memory: key is required for recall"}
            return {"status": "ok", "key": key, "value": self.working_memory.get(str(key))}

        if action in ("clear",):
            self.working_memory.clear()
            self._record_trace("working_memory", {"action": "clear"})
            return {"status": "ok", "cleared": True}

        # Default/status
        status = {
            "status": "ok",
            "size": len(self.working_memory),
            "keys": list(self.working_memory.keys())[:20],
        }
        self._record_trace("working_memory", status)
        return status

    def record_intent(self, params: dict[str, Any]) -> dict[str, Any]:
        """Record or update the current intent metadata."""
        intent = {
            "goal": params.get("goal") or params.get("arg0"),
            "constraints": params.get("constraints"),
            "success": params.get("success") or params.get("definition_of_done"),
            "tags": params.get("tags"),
        }
        # Keep raw params for completeness
        intent["meta"] = params
        self.intent_stack.append(intent)
        self._record_trace("intent", intent)
        return {"status": "ok", "intent": intent, "stack_depth": len(self.intent_stack)}

    def record_decision(self, params: dict[str, Any]) -> dict[str, Any]:
        """Record a decision for traceability."""
        decision = {
            "label": params.get("label") or params.get("arg0"),
            "rationale": params.get("rationale") or params.get("why") or params.get("arg1"),
            "option": params.get("option"),
            "timestamp": time.time(),
        }
        self.decision_log.append(decision)
        self._record_trace("decision", decision)
        return {"status": "ok", "decision": decision, "count": len(self.decision_log)}

    def set_profile(self, params: dict[str, Any]) -> dict[str, Any]:
        """Set the active cognitive accessibility profile."""
        profile = params.get("profile") or params.get("arg0") or params.get("name")
        if profile is None:
            return {"status": "error", "message": "profile name is required"}
        self.profile = str(profile).lower()
        self._record_trace("profile", {"profile": self.profile})
        return {"status": "ok", "profile": self.profile}

    def push_scope(self, name: str | None, meta: dict[str, Any]) -> None:
        """Enter a cognitive scope boundary."""
        scope = {"name": name or f"scope_{len(self.scope_stack)}", "meta": meta}
        self.scope_stack.append(scope)
        self._record_trace("scope_enter", scope)

    def pop_scope(self) -> None:
        """Exit the current cognitive scope boundary."""
        if self.scope_stack:
            scope = self.scope_stack.pop()
            self._record_trace("scope_exit", scope)

    def toggle_trace(self, params: dict[str, Any]) -> dict[str, Any]:
        """Turn reasoning trace on or off."""
        # Accept on/off/bool
        if "enabled" in params:
            enabled = bool(params["enabled"])
        elif "arg0" in params:
            enabled = str(params["arg0"]).lower() in ("1", "true", "on", "yes")
        else:
            enabled = True
        self.trace_enabled = enabled
        return {"status": "ok", "trace_enabled": self.trace_enabled}

    def explain_step(self, params: dict[str, Any]) -> dict[str, Any]:
        """Provide an explainability snapshot using recorded traces and intents."""
        summary = {
            "profile": self.profile,
            "intents": self.intent_stack[-3:],
            "decisions": self.decision_log[-5:],
            "last_analysis": self.last_analysis,
            "lint_warnings": self.lint_warnings[-3:],
            "current_scope": self.scope_stack[-1] if self.scope_stack else None,
            "trace_tail": self.trace_log[-10:] if self.trace_enabled else [],
        }
        self._record_trace("explain_step", {"requested": True})
        return summary

    def _compute_intent_overlap(self, goal: str, activity: str) -> float:
        """Simple token-overlap heuristic for intent drift detection."""
        if not goal or not activity:
            return 1.0 if not goal else 0.0
        goal_tokens = set(goal.lower().split())
        act_tokens = set(activity.lower().split())
        if not goal_tokens:
            return 0.0
        return len(goal_tokens & act_tokens) / len(goal_tokens)

    def _record_trace(self, event_type: str, payload: dict[str, Any]) -> None:
        """Record an event if tracing is enabled."""
        if not self.trace_enabled:
            return
        self.trace_log.append(
            {
                "type": event_type,
                "payload": payload,
                "timestamp": time.time(),
            }
        )

    def lint_context(self, params: dict[str, Any]) -> dict[str, Any]:
        """Run deterministic cognitive lint checks on a provided context."""
        context = str(params.get("context") or params.get("code") or params.get("arg0") or "")
        warnings: list[str] = []

        if (
            self.intent_stack
            and "cognitive_check(" not in context
            and "explain_step(" not in context
        ):
            warnings.append(
                "Intent declared without drift checks (add cognitive_check or explain_step)"
            )

        risky_tokens = ("delete", "drop", "truncate", "rm ", "remove", "wipe")
        if any(tok in context.lower() for tok in risky_tokens) and not self.decision_log:
            warnings.append("Risky operation detected without decision rationale")

        lines = [line for line in context.splitlines() if line.strip()]
        if len(lines) > 200:
            warnings.append("High line count (200+): consider cognitive_scope or refactor")

        lint_report = {"warnings": warnings, "warning_count": len(warnings)}
        if warnings:
            self.lint_warnings.append(lint_report)
        return lint_report

    def export_trace(self, params: dict[str, Any]) -> dict[str, Any]:
        """Export trace/logs to JSON file or return payload."""
        payload = self._report_payload()
        path = params.get("path") or params.get("file") or params.get("arg0")
        if not path:
            return {"status": "ok", "payload": payload}
        try:
            import json

            with open(str(path), "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2)
            return {"status": "ok", "path": str(path)}
        except Exception as exc:
            return {"status": "error", "message": str(exc)}

    def report(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Return a snapshot suitable for docs or explainability output."""
        return self._report_payload()

    def evaluate_scope_budget(self, meta: dict[str, Any], body: list[Any]) -> list[str]:
        """Evaluate scope complexity against budget metadata."""
        budget = meta.get("budget") or meta.get("max_complexity") or meta.get("max_statements")
        if budget is None:
            return []
        try:
            budget_val = int(budget)
        except Exception:
            return []

        complexity = self._estimate_complexity(body)
        if complexity <= budget_val:
            return []
        warning = f"Scope complexity {complexity} exceeds budget {budget_val}"
        self.lint_warnings.append({"warnings": [warning], "warning_count": 1})
        return [warning]

    def _estimate_complexity(self, body: list[Any]) -> int:
        """Estimate complexity by walking statement nodes."""
        if not body:
            return 0
        total = 0
        for stmt in body:
            total += 1
            total += self._nested_complexity(stmt)
        return total

    def _nested_complexity(self, stmt: Any) -> int:
        """Recursively count nested statements for complexity."""
        nested = 0
        for attr in ("body", "if_body", "else_body", "try_body", "finally_body"):
            block = getattr(stmt, attr, None)
            if isinstance(block, list):
                nested += len(block)
                for child in block:
                    nested += self._nested_complexity(child)
        for attr in ("elif_clauses", "catch_clauses"):
            block = getattr(stmt, attr, None)
            if isinstance(block, list):
                for child in block:
                    nested += self._nested_complexity(child)
        return nested

    def _attention_alerts(self, load: str) -> list[str]:
        """Compute attention alerts based on active focus sessions."""
        alerts: list[str] = []
        if not self.focus_sessions:
            return alerts
        if load == "high":
            alerts.append("High cognitive load during focus session: consider a short break")
        now = time.time()
        for session in self.focus_sessions:
            started_at = session.get("started_at")
            minutes = session.get("minutes")
            if started_at and minutes and (now - started_at) > (minutes * 60):
                alerts.append("Focus session exceeded planned duration")
        self.last_attention_alerts = alerts
        return alerts

    def _report_payload(self) -> dict[str, Any]:
        return {
            "profile": self.profile,
            "intents": self.intent_stack[-5:],
            "decisions": self.decision_log[-10:],
            "last_analysis": self.last_analysis,
            "lint_warnings": self.lint_warnings[-5:],
            "scope": self.scope_stack[-1] if self.scope_stack else None,
            "attention_alerts": self.last_attention_alerts,
            "trace_enabled": self.trace_enabled,
            "trace": self.trace_log[-20:] if self.trace_enabled else [],
        }


class SonaFunction:
    """Represents a function in Sona"""

    def __init__(
        self,
        name: str,
        parameters: list[str],
        varargs_param: str | None,
        default_values: dict[str, Any] | None,
        body: Any,
        interpreter,
        cognitive_context: dict[str, Any] | None = None,
        closure: dict[str, Any] | None = None,
    ):
        self.name = name
        self.parameters = parameters
        self.varargs_param = varargs_param
        self.default_values = default_values or {}
        self.body = body
        self.interpreter = interpreter
        self.cognitive_context = cognitive_context or {}
        self.closure = closure

    def call(self, arguments: list[Any], keyword_arguments: dict[str, Any] | None = None) -> Any:
        """Call the function with given arguments"""
        keyword_arguments = keyword_arguments or {}

        bound: dict[str, Any] = {}
        extra_positional: list[Any] = []

        # Bind positional arguments
        for i, value in enumerate(arguments):
            if i < len(self.parameters):
                bound[self.parameters[i]] = value
            else:
                extra_positional.append(value)

        if extra_positional and not self.varargs_param:
            raise SonaRuntimeError(
                f"Function '{self.name}' expects {len(self.parameters)} "
                f"arguments, got {len(arguments)}",
                diagnostic_id="SONA-RUNTIME-001",
            )

        # Bind keyword arguments
        for key, value in keyword_arguments.items():
            if key in bound:
                raise SonaRuntimeError(
                    f"Function '{self.name}' got multiple values for argument '{key}'",
                    diagnostic_id="SONA-RUNTIME-001",
                )
            if key in self.parameters:
                bound[key] = value
            else:
                raise SonaRuntimeError(
                    f"Function '{self.name}' got an unexpected keyword argument '{key}'",
                    diagnostic_id="SONA-RUNTIME-001",
                )

        # Fill missing parameters from defaults
        for param in self.parameters:
            if param in bound:
                continue
            if param not in self.default_values:
                raise SonaRuntimeError(
                    f"Function '{self.name}' missing required argument: {param}",
                    diagnostic_id="SONA-RUNTIME-001",
                )

            default_expr = self.default_values[param]
            # Defaults are stored as AST Expressions; evaluate in caller context
            if hasattr(default_expr, "evaluate"):
                bound[param] = default_expr.evaluate(self.interpreter)
            else:
                bound[param] = default_expr

        # Bind varargs
        if self.varargs_param:
            bound[self.varargs_param] = extra_positional

        # Push new scope for function execution
        self.interpreter._enter_call(self.name)
        closure_active = False
        if self.closure is not None:
            self.interpreter.memory.push_frame(self.closure, f"closure:{self.name}")
            closure_active = True

        self.interpreter.memory.push_scope(f"function:{self.name}")

        try:
            # Set parameters as local variables
            for param in self.parameters:
                self.interpreter.memory.set_local_variable(param, bound[param])

            if self.varargs_param:
                self.interpreter.memory.set_local_variable(
                    self.varargs_param, bound.get(self.varargs_param, [])
                )

            # Execute function body
            result = self.interpreter.execute_block(self.body)
            return result
        except ReturnValue as ret:
            return ret.value
        except Exception as exc:
            stack = tuple(self.interpreter.memory.call_stack)
            if isinstance(exc, SonaError):
                if not exc.diagnostic.call_stack:
                    exc.diagnostic.call_stack = stack
            else:
                exc._sona_call_stack = stack
            raise
        finally:
            # Always pop the function scope
            self.interpreter.memory.pop_scope()
            if closure_active:
                self.interpreter.memory.pop_scope()
            self.interpreter._leave_call()


class SonaUnifiedInterpreter:
    """
    Unified interpreter for the Sona programming language.
    Supports cognitive programming, AI assistance, and enhanced control flow.
    """

    def __init__(
        self,
        *,
        project_root: str | Path | None = None,
        resume_from_latest_checkpoint: bool = False,
        preload_stdlib: bool = False,
        persistent_memory: bool | None = None,
        maximum_call_depth: int = 512,
        maximum_loop_iterations: int = 10_000_000,
        maximum_execution_time_ms: int = 300_000,
        maximum_output_bytes: int = 10_485_760,
        compatibility_mode: str = "auto",
    ):
        """Initialize the interpreter with all necessary components"""
        self.memory = SonaMemoryManager()
        self.functions = {}
        self.modules = {}
        self.ai_enabled = False
        self.debug_mode = False
        self.execution_stack = []
        self.maximum_call_depth = int(maximum_call_depth)
        self.maximum_loop_iterations = int(maximum_loop_iterations)
        self.maximum_execution_time_ms = int(maximum_execution_time_ms)
        self.maximum_output_bytes = int(maximum_output_bytes)
        self._call_depth = 0
        self._loop_iterations = 0
        self._output_bytes = 0
        self._execution_started = time.monotonic()
        if compatibility_mode not in {"auto", "sona", "python"}:
            raise ValueError("compatibility_mode must be auto, sona, or python")
        self.compatibility_mode = compatibility_mode
        self._init_options = {
            "project_root": project_root,
            "resume_from_latest_checkpoint": resume_from_latest_checkpoint,
            "preload_stdlib": preload_stdlib,
            "persistent_memory": persistent_memory,
            "maximum_call_depth": maximum_call_depth,
            "maximum_loop_iterations": maximum_loop_iterations,
            "maximum_execution_time_ms": maximum_execution_time_ms,
            "maximum_output_bytes": maximum_output_bytes,
            "compatibility_mode": compatibility_mode,
        }
        self._closed = False
        self.focus_block_stack = []
        self.focus_block_active = False
        self.suppress_diagnostics = False
        self.auto_ai_suggestions_enabled = True
        self._pending_focus_restore = None
        self.active_goal_stack: list[str] = []
        self.last_processed_episode_id: str | None = None
        self.last_recorded_episode_id: str | None = None
        self.restored_checkpoint = None

        # Initialize module system
        self.project_root = (Path(project_root) if project_root else Path.cwd()).resolve()
        self.safe_mode = False
        self.stdlib_capabilities = None
        self._init_options["project_root"] = self.project_root
        self.module_system = SimpleModuleSystem(self, project_root=self.project_root)

        # Initialize cognitive assistant
        self.cognitive_assistant = CognitiveAssistant()
        self.cognitive_monitor = CognitiveMonitor(self, self.cognitive_assistant)
        self.session_start_time = time.time()
        self.current_context = ""
        if persistent_memory is None:
            persistent_memory = os.getenv("SONA_RUNTIME_MEMORY", "").strip().lower() in {
                "1",
                "true",
                "yes",
                "on",
            }
        self.persistent_memory = bool(persistent_memory)
        self._init_options["persistent_memory"] = self.persistent_memory
        if self.persistent_memory:
            self._setup_runtime_memory()

        # Initialize built-in functions
        self._setup_builtins()
        self._builtin_names = set(self.memory.global_scope)

        # Stdlib modules resolve on demand. Preloading remains available for
        # tooling, but default startup stays light for CLI execution.
        self.stdlib_status = {"loaded": [], "errors": {}}
        if preload_stdlib:
            self.stdlib_status = self.module_system.load_stdlib_modules()
        if resume_from_latest_checkpoint:
            self.restored_checkpoint = self.restore_latest_checkpoint()

    def _setup_runtime_memory(self) -> None:
        """Wire the persistent runtime memory helpers used by governance tests."""
        try:
            from .runtime.memory.advanced import (
                AuditKernel,
                ComplianceReporter,
                PolicyKernel,
                RuntimeMemoryIntake,
                SQLiteMemoryStore,
                default_runtime_policy,
            )
            from .runtime.memory.internal import (
                CheckpointManager,
                GoalContinuationManager,
            )
        except Exception:
            return

        self.runtime_agent_id = "sona.local"
        self.runtime_session_id = "default"
        self.runtime_workspace_id = str(self.project_root.resolve())
        self.runtime_project_id = self.project_root.name or "sona"
        db_path = self.project_root / ".sona" / "runtime_memory.db"
        self.runtime_memory_store = SQLiteMemoryStore(db_path)
        self.runtime_memory_policy = default_runtime_policy()
        self.runtime_policy_kernel = PolicyKernel(self.runtime_memory_policy)
        self.runtime_audit_kernel = AuditKernel(self.runtime_memory_store)
        self.runtime_compliance_reporter = ComplianceReporter(
            self.runtime_memory_store,
            policy_kernel=self.runtime_policy_kernel,
            audit_kernel=self.runtime_audit_kernel,
        )
        self.runtime_memory_intake = RuntimeMemoryIntake(
            self.runtime_memory_store,
            policy_kernel=self.runtime_policy_kernel,
            audit_kernel=self.runtime_audit_kernel,
        )
        self.goal_manager = GoalContinuationManager(
            self.runtime_memory_store,
            interpreter=self,
        )
        self.checkpoint_manager = CheckpointManager(
            self.runtime_memory_store,
            interpreter=self,
            goal_manager=self.goal_manager,
            policy_kernel=self.runtime_policy_kernel,
            audit_kernel=self.runtime_audit_kernel,
        )

    def _check_deadline(self) -> None:
        elapsed_ms = (time.monotonic() - self._execution_started) * 1000
        if elapsed_ms > self.maximum_execution_time_ms:
            raise SonaRuntimeError(
                "Maximum execution time exceeded.",
                code=ErrorCode.TIMEOUT_ERROR,
                suggestion="Increase the limit only for trusted programs.",
                diagnostic_id="SONA-RUNTIME-012",
            )

    def _enter_call(self, name: str) -> None:
        self._check_deadline()
        if self._call_depth >= self.maximum_call_depth:
            raise SonaRuntimeError(
                f"Maximum call depth exceeded while calling '{name}'.",
                code=ErrorCode.RECURSION_LIMIT,
                diagnostic_id="SONA-RUNTIME-010",
            )
        self._call_depth += 1

    def _leave_call(self) -> None:
        self._call_depth = max(0, self._call_depth - 1)

    def _record_loop_iteration(self) -> None:
        self._check_deadline()
        self._loop_iterations += 1
        if self._loop_iterations > self.maximum_loop_iterations:
            raise SonaRuntimeError(
                "Maximum loop iteration count exceeded.",
                code=ErrorCode.TIMEOUT_ERROR,
                suggestion="Review loop termination or raise the governed limit.",
                diagnostic_id="SONA-RUNTIME-011",
            )

    def record_memory_episode(
        self,
        *,
        kind: str,
        payload: dict[str, Any] | None = None,
        source_type: str = "runtime",
        importance: float | None = None,
        classification: Any = None,
        confidence: float | None = None,
    ):
        intake = getattr(self, "runtime_memory_intake", None)
        if intake is None:
            return None
        identity = self._runtime_execution_identity()
        if identity.goal_id is None and getattr(self, "active_goal_stack", None):
            identity.goal_id = self.active_goal_stack[-1]
        episode = intake.append_episode(
            kind=kind,
            source_type=source_type,
            payload=payload or {},
            execution_identity=identity,
            importance=importance,
            classification=classification,
            confidence=confidence,
        )
        if episode is not None:
            self.last_recorded_episode_id = episode.id
        return episode

    def _runtime_execution_identity(self):
        from .runtime.memory.advanced import RuntimeExecutionIdentity

        return RuntimeExecutionIdentity(
            agent_id=self.runtime_agent_id,
            session_id=self.runtime_session_id,
            workspace_id=self.runtime_workspace_id,
            project_id=self.runtime_project_id,
        )

    def export_checkpoint_state(self, *, reason: str | None = None) -> dict[str, Any]:
        monitor = self.cognitive_monitor
        return {
            "reason": reason,
            "working_memory": dict(monitor.working_memory),
            "intent_stack": list(monitor.intent_stack),
            "decision_log": list(monitor.decision_log),
            "scope_stack": list(monitor.scope_stack),
            "current_context": self.current_context,
            "focus_block_active": bool(self.focus_block_active),
        }

    def _capture_focus_stack(self) -> list[dict[str, Any]]:
        return list(getattr(self.cognitive_monitor, "focus_sessions", []))

    def _apply_checkpoint_restoration(self, restoration) -> None:
        if restoration is None or not restoration.success:
            return
        monitor = self.cognitive_monitor
        monitor.working_memory = dict(restoration.restored_working_memory)
        monitor.intent_stack = list(restoration.restored_intent_stack)
        monitor.decision_log = list(restoration.restored_decision_log)
        monitor.scope_stack = list(restoration.restored_scope_stack)
        monitor.focus_sessions = list(restoration.restored_focus_stack)
        self.current_context = restoration.restored_current_context or ""
        self.focus_block_active = bool(restoration.restored_focus_active)
        self.last_processed_episode_id = restoration.last_processed_episode_id
        self.restored_checkpoint = restoration

    def create_checkpoint(self, reason: str):
        return self.checkpoint_manager.create_checkpoint(reason=reason)

    def restore_latest_checkpoint(self):
        restoration = self.checkpoint_manager.restore_latest_checkpoint(self.runtime_agent_id)
        self._apply_checkpoint_restoration(restoration)
        return restoration

    def restore_checkpoint(self, checkpoint_id: str):
        restoration = self.checkpoint_manager.restore_checkpoint(checkpoint_id)
        self._apply_checkpoint_restoration(restoration)
        return restoration

    def list_active_or_suspended_goals(self, **kwargs):
        return self.goal_manager.list_active_or_suspended_goals(**kwargs)

    def get_active_goal(self):
        return self.goal_manager.get_active_goal()

    def open_goal(self, title: str, **kwargs):
        return self.goal_manager.open_goal(title, **kwargs)

    def resume_goal(self, goal_id: str, **kwargs):
        return self.goal_manager.resume_goal(goal_id, **kwargs)

    def suspend_goal(self, goal_id: str, **kwargs):
        return self.goal_manager.suspend_goal(goal_id, **kwargs)

    def complete_goal(self, goal_id: str, **kwargs):
        return self.goal_manager.complete_goal(goal_id, **kwargs)

    def abandon_goal(self, goal_id: str, **kwargs):
        return self.goal_manager.abandon_goal(goal_id, **kwargs)

    def run_goal_continuation_step(self, **kwargs):
        return self.goal_manager.continue_goal_once(**kwargs)

    def _setup_builtins(self):
        """Setup built-in functions and variables"""
        # Built-in functions
        gv = self.memory.set_variable
        gv("print", self._builtin_print, global_scope=True)
        gv("len", self._builtin_len, global_scope=True)
        gv("type", self._builtin_type, global_scope=True)
        gv("str", self._builtin_str, global_scope=True)
        gv("int", self._builtin_int, global_scope=True)
        gv("float", self._builtin_float, global_scope=True)
        gv("bool", self._builtin_bool, global_scope=True)
        gv("list", self._builtin_list, global_scope=True)
        gv("dict", self._builtin_dict, global_scope=True)
        gv("set", self._builtin_set, global_scope=True)
        gv("range", self._builtin_range, global_scope=True)
        gv("sum", self._builtin_sum, global_scope=True)
        gv("max", self._builtin_max, global_scope=True)
        gv("min", self._builtin_min, global_scope=True)

        # Cognitive AI built-in functions
        self.memory.set_variable("think", self._cognitive_think, global_scope=True)
        self.memory.set_variable("remember", self._cognitive_remember, global_scope=True)
        self.memory.set_variable("focus", self._cognitive_focus, global_scope=True)
        self.memory.set_variable("analyze_load", self._cognitive_analyze_load, global_scope=True)
        self.memory.set_variable(
            "cognitive_check", self._builtin_cognitive_check, global_scope=True
        )
        self.memory.set_variable("focus_mode", self._builtin_focus_mode, global_scope=True)
        self.memory.set_variable("working_memory", self._builtin_working_memory, global_scope=True)
        self.memory.set_variable("cognitive_load", self._cognitive_analyze_load, global_scope=True)
        self.memory.set_variable("check_focus", self._builtin_check_focus, global_scope=True)
        self.memory.set_variable("intent", self._builtin_intent, global_scope=True)
        self.memory.set_variable("decision", self._builtin_decision, global_scope=True)
        self.memory.set_variable(
            "cognitive_trace", self._builtin_cognitive_trace, global_scope=True
        )
        self.memory.set_variable("explain_step", self._builtin_explain_step, global_scope=True)
        self.memory.set_variable("profile", self._builtin_profile, global_scope=True)
        self.memory.set_variable("cognitive_lint", self._builtin_cognitive_lint, global_scope=True)
        self.memory.set_variable(
            "cognitive_report", self._builtin_cognitive_report, global_scope=True
        )
        self.memory.set_variable(
            "cognitive_export", self._builtin_cognitive_export, global_scope=True
        )

        # REAL AI-Native Language Features - NO MOCKS
        self.memory.set_variable("ai_complete", self._real_ai_complete, global_scope=True)
        self.memory.set_variable("ai_explain", self._real_ai_explain, global_scope=True)
        self.memory.set_variable("ai_simplify", self._real_ai_simplify, global_scope=True)
        self.memory.set_variable("ai_debug", self._real_ai_debug, global_scope=True)
        # Week 2: Advanced AI Programming Constructs
        self.memory.set_variable("ai_reason", self._real_ai_reason, global_scope=True)
        self.memory.set_variable("ai_refactor", self._real_ai_refactor, global_scope=True)
        self.memory.set_variable("ai_test", self._real_ai_test, global_scope=True)
        self.memory.set_variable("ai_analyze", self._real_ai_analyze, global_scope=True)
        self.memory.set_variable("ai_generate", self._real_ai_generate, global_scope=True)
        # Week 3: AI-Enhanced Development Environment Integration
        self.memory.set_variable("ai_context", self._real_ai_context, global_scope=True)
        self.memory.set_variable("ai_suggest", self._real_ai_suggest, global_scope=True)
        self.memory.set_variable("ai_document", self._real_ai_document, global_scope=True)
        self.memory.set_variable("ai_optimize", self._real_ai_optimize, global_scope=True)
        self.memory.set_variable("ai_security", self._real_ai_security, global_scope=True)
        self.memory.set_variable("ai_mentor", self._real_ai_mentor, global_scope=True)
        self.memory.set_variable("generate_code", self._real_ai_generate_code, global_scope=True)
        self.memory.set_variable(
            "complete_function", self._real_ai_complete_function, global_scope=True
        )
        self.memory.set_variable("explain_code", self._real_ai_explain_code, global_scope=True)
        self.memory.set_variable(
            "suggest_improvements", self._real_ai_suggest_improvements, global_scope=True
        )
        self.memory.set_variable("when_confused", self._cognitive_when_confused, global_scope=True)
        self.memory.set_variable(
            "break_if_overwhelmed", self._cognitive_break_if_overwhelmed, global_scope=True
        )
        self.memory.set_variable("simplify_task", self._cognitive_simplify_task, global_scope=True)
        self.memory.set_variable(
            "review_progress", self._cognitive_review_progress, global_scope=True
        )

        # Day 3C: Advanced AI Constructs
        self.memory.set_variable("adaptive_learning", self._ai_adaptive_learning, global_scope=True)
        self.memory.set_variable("meta_cognition", self._ai_meta_cognition, global_scope=True)
        self.memory.set_variable(
            "dynamic_context_switching", self._ai_dynamic_context_switching, global_scope=True
        )
        self.memory.set_variable(
            "multi_step_reasoning", self._ai_multi_step_reasoning, global_scope=True
        )

        # Built-in variables
        self.memory.set_variable("__version__", "0.17.0", global_scope=True)
        self.memory.set_variable("__sona__", True, global_scope=True)
        self.memory.set_variable("True", True, global_scope=True)
        self.memory.set_variable("False", False, global_scope=True)
        self.memory.set_variable("None", None, global_scope=True)
        self.memory.set_variable("nil", None, global_scope=True)

    def _builtin_print(self, *args):
        """Built-in print function"""
        text = " ".join(str(arg) for arg in args) + "\n"
        self._output_bytes += len(text.encode("utf-8", errors="replace"))
        if self._output_bytes > self.maximum_output_bytes:
            raise SonaRuntimeError(
                "Maximum output size exceeded.",
                code=ErrorCode.RUNTIME_ERROR,
                suggestion="Reduce output or raise the governed output limit.",
                diagnostic_id="SONA-RUNTIME-013",
            )
        print(*args)
        return None

    def _builtin_len(self, obj):
        """Built-in len function"""
        return len(obj)

    def _builtin_type(self, obj):
        """Built-in type function"""
        return type(obj).__name__

    def _builtin_str(self, obj):
        """Built-in str function"""
        return str(obj)

    def _builtin_int(self, obj):
        """Built-in int function"""
        return int(obj)

    def _builtin_float(self, obj):
        """Built-in float function"""
        return float(obj)

    def _builtin_bool(self, obj):
        """Built-in bool function"""
        return bool(obj)

    def _builtin_list(self, obj=None):
        """Built-in list function"""
        if obj is None:
            return []
        return list(obj)

    def _builtin_dict(self, *args, **kwargs):
        """Built-in dict function"""
        return dict(*args, **kwargs)

    def _builtin_set(self, obj=None):
        """Built-in set function"""
        if obj is None:
            return set()
        if isinstance(obj, set):
            return set(obj)
        if isinstance(obj, dict):
            return set(obj.keys())
        return set(obj)

    def _builtin_range(self, *args):
        """Built-in range function"""
        return list(range(*args))

    def _builtin_sum(self, iterable, start=0):
        """Built-in sum function"""
        return sum(iterable, start)

    def _builtin_max(self, *args):
        """Built-in max function"""
        if len(args) == 1 and hasattr(args[0], "__iter__"):
            return max(args[0])
        return max(args)

    def _builtin_min(self, *args):
        """Built-in min function"""
        if len(args) == 1 and hasattr(args[0], "__iter__"):
            return min(args[0])
        return min(args)

    def _builtin_cognitive_check(self, *args, **kwargs):
        """Built-in cognitive_check(...) function that routes to the monitor."""
        return self._call_cognitive_monitor("check_cognitive_load", args, kwargs)

    def _builtin_focus_mode(self, *args, **kwargs):
        """Built-in focus_mode(...) helper."""
        return self._call_cognitive_monitor("configure_focus_mode", args, kwargs)

    def _builtin_working_memory(self, *args, **kwargs):
        """Built-in working_memory(...) helper for storing/recalling values."""
        kw = dict(kwargs)
        if "action" not in kw and not args:
            kw["action"] = "status"
        return self._call_cognitive_monitor("manage_working_memory", args, kw)

    def _builtin_check_focus(self, *args, **kwargs):
        """Check current focus session status."""
        return self._call_cognitive_monitor("configure_focus_mode", (), {"action": "status"})

    def _builtin_intent(self, *args, **kwargs):
        """Record intent metadata."""
        return self._call_cognitive_monitor("record_intent", args, kwargs)

    def _builtin_decision(self, *args, **kwargs):
        """Record a decision/rationale."""
        return self._call_cognitive_monitor("record_decision", args, kwargs)

    def _builtin_cognitive_trace(self, *args, **kwargs):
        """Toggle reasoning trace on/off."""
        return self._call_cognitive_monitor("toggle_trace", args, kwargs)

    def _builtin_explain_step(self, *args, **kwargs):
        """Return an explainability snapshot."""
        return self._call_cognitive_monitor("explain_step", args, kwargs)

    def _builtin_profile(self, *args, **kwargs):
        """Set or declare a cognitive accessibility profile."""
        return self._call_cognitive_monitor("set_profile", args, kwargs)

    def _builtin_cognitive_lint(self, *args, **kwargs):
        """Run cognitive lint checks on provided context."""
        return self._call_cognitive_monitor("lint_context", args, kwargs)

    def _builtin_cognitive_report(self, *args, **kwargs):
        """Return a structured cognitive report."""
        return self._call_cognitive_monitor("report", args, kwargs)

    def _builtin_cognitive_export(self, *args, **kwargs):
        """Export trace/report to a JSON file."""
        return self._call_cognitive_monitor("export_trace", args, kwargs)

    def _call_cognitive_monitor(self, method_name: str, args, kwargs):
        """Normalize arguments and dispatch to the cognitive monitor."""
        monitor = getattr(self, "cognitive_monitor", None)
        if not monitor:
            raise RuntimeError("Cognitive monitor is not available")
        payload = self._build_cognitive_payload(args, kwargs)
        method = getattr(monitor, method_name)
        return method(payload)

    def _build_cognitive_payload(self, args, kwargs):
        """Convert positional/keyword args to a payload map for the monitor."""
        payload = {f"arg{i}": arg for i, arg in enumerate(args or [])}
        payload.update(kwargs)
        return payload

    def _format_cognitive_context(self) -> str | None:
        monitor = getattr(self, "cognitive_monitor", None)
        if not monitor:
            return None
        intent = monitor.intent_stack[-1] if monitor.intent_stack else {}
        goal = intent.get("goal") or intent.get("intent") or intent.get("arg0")
        drift = None
        if monitor.last_analysis:
            drift = monitor.last_analysis.get("intent_drift_score")
        parts = []
        if monitor.profile:
            parts.append(f"profile={monitor.profile}")
        if goal:
            parts.append(f"intent={goal}")
        if drift is not None:
            parts.append(f"drift={drift:.2f}")
        if monitor.decision_log:
            parts.append(f"decisions={len(monitor.decision_log)}")
        return " ".join(parts) if parts else None

    def _explain_exception(
        self,
        exc: Exception,
        code: str | None = None,
        filename: str | None = None,
    ) -> str:
        """Return a cognitive-first explanation for an exception."""
        if isinstance(exc, SonaRuntimeError) and getattr(exc, "_sona_explained", False):
            return str(exc)
        try:
            from .utils.error_explainer import explain_error
        except Exception:
            return str(exc)

        monitor = getattr(self, "cognitive_monitor", None)
        intent = None
        if monitor and monitor.intent_stack:
            intent = (
                monitor.intent_stack[-1].get("goal")
                or monitor.intent_stack[-1].get("intent")
                or monitor.intent_stack[-1].get("arg0")
            )
        return explain_error(
            exc,
            filename=filename,
            source=code,
            intent=intent,
            suppress_details=self.suppress_diagnostics,
        )

    @property
    def current_scope(self):
        """Return the current active scope (top-most local or global)."""
        if self.memory.local_scopes:
            return self.memory.local_scopes[-1]
        return self.memory.global_scope

    # ========================================================================
    # FUNCTION MANAGEMENT (v0.9.6)
    # ========================================================================

    def define_function(self, name: str, func_def):
        """Define a user function"""
        monitor = getattr(self, "cognitive_monitor", None)
        cognitive_context = None
        module_context = getattr(self, "_module_context", None)
        if monitor:
            cognitive_context = {
                "profile": monitor.profile,
                "intent": monitor.intent_stack[-1] if monitor.intent_stack else None,
                "decisions": monitor.decision_log[-3:],
            }
        self.functions[name] = SonaFunction(
            name=name,
            parameters=func_def.parameters,
            varargs_param=getattr(func_def, "varargs_param", None),
            default_values=getattr(func_def, "default_values", None),
            body=func_def.body,
            interpreter=self,
            cognitive_context=cognitive_context,
            closure=module_context,
        )
        # Also register in variable scope for calling
        self.memory.set_variable(name, self.functions[name], global_scope=True)

    def call_function(
        self, name: str, arguments: list[Any], keyword_arguments: dict[str, Any] | None = None
    ) -> Any:
        """Call a user-defined or built-in function"""
        # Check built-in functions first
        if name == "range":
            if len(arguments) == 1:
                return list(range(int(arguments[0])))
            elif len(arguments) == 2:
                return list(range(int(arguments[0]), int(arguments[1])))
            elif len(arguments) == 3:
                return list(range(int(arguments[0]), int(arguments[1]), int(arguments[2])))
            else:
                raise SonaRuntimeError(
                    f"range() takes 1-3 arguments, got {len(arguments)}",
                    diagnostic_id="SONA-RUNTIME-001",
                )
        elif name == "len":
            if len(arguments) != 1:
                raise SonaRuntimeError(
                    f"len() takes exactly 1 argument, got {len(arguments)}",
                    diagnostic_id="SONA-RUNTIME-001",
                )
            return len(arguments[0])

        # Check user-defined functions
        if name not in self.functions:
            raise NameError(f"Function '{name}' is not defined")

        func = self.functions[name]
        return func.call(arguments, keyword_arguments)

    def execute_block(self, statements: list) -> Any:
        """Execute a block of Sona AST statements"""
        result = None
        for stmt in statements:
            try:
                if hasattr(stmt, "execute"):
                    # Custom Sona AST node
                    result = stmt.execute(self)
                elif hasattr(stmt, "evaluate"):
                    # Custom Sona AST node
                    result = stmt.evaluate(self)
                else:
                    # Python AST node or other
                    result = self.execute_ast_node(stmt)
            except (BreakException, ContinueException):
                # Re-raise break/continue to propagate to enclosing loop
                raise
        return result

    # Alias for compatibility with AST nodes
    def execute_statements(self, statements: list) -> Any:
        """Alias for execute_block for AST node compatibility"""
        return self.execute_block(statements)

    # ========================================================================
    # CODE INTERPRETATION
    # ========================================================================

    def interpret(self, code: str, filename: str = "<string>") -> Any:
        """
        Interpret Sona code from a string

        Args:
            code: The Sona source code
            filename: Optional filename for error reporting

        Returns:
            The result of the interpretation
        """
        self._execution_started = time.monotonic()
        self._loop_iterations = 0
        self._output_bytes = 0
        try:
            if self.compatibility_mode == "python":
                return self.execute_python_like(code, filename)
            self.record_memory_episode(
                kind="user_input",
                source_type="runtime",
                importance=0.3,
                payload={
                    "filename": filename,
                    "line_count": len(str(code or "").splitlines()),
                    "source_sha256": hashlib.sha256(
                        str(code or "").encode("utf-8", errors="replace")
                    ).hexdigest(),
                },
            )
            return self._execute_sona_code(code, filename)
        except Exception as e:
            try:
                self.record_memory_episode(
                    kind="interpret_failure",
                    source_type="runtime",
                    importance=0.9,
                    payload={
                        "filename": filename,
                        "error_type": type(e).__name__,
                        "error_sha256": hashlib.sha256(
                            str(e).encode("utf-8", errors="replace")
                        ).hexdigest(),
                    },
                )
            except Exception:
                pass
            if self.debug_mode:
                traceback.print_exc()
            if isinstance(e, SonaError):
                self._restore_focus_after_error()
                raise
            message = self._explain_exception(e, code=code, filename=filename)
            self._restore_focus_after_error()
            err = SonaRuntimeError(
                message,
                diagnostic_id="SONA-SEM-002"
                if isinstance(e, (BreakException, ContinueException, ReturnValue))
                else None,
                call_stack=tuple(getattr(e, "_sona_call_stack", ())),
            )
            err._sona_explained = True
            raise err from e

    def _is_sona_syntax(self, code: str) -> bool:
        """Detect if code contains Sona-specific syntax"""

        # AI-native function names that should use Python execution
        ai_functions = [
            "think",
            "remember",
            "focus",
            "analyze_load",
            "generate_code",
            "complete_function",
            "explain_code",
            "suggest_improvements",
            "when_confused",
            "break_if_overwhelmed",
            "simplify_task",
            "review_progress",
            # Day 3C: Advanced AI Constructs
            "adaptive_learning",
            "meta_cognition",
            "dynamic_context_switching",
            "multi_step_reasoning",
        ]

        # Check for AI function calls - these should use Python execution
        for func_name in ai_functions:
            if f"{func_name}(" in code:
                return False  # Force Python execution for AI functions

        sona_keywords = [
            "let",
            "const",
            "func",
            "function",
            "=>",
            "if",
            "else",
            "while",
            "for",
            "match",
            "case",
            "class",
            "extends",
            "import",
            "export",
            "true",
            "false",
            "null",
            "undefined",
            "intent",
            "decision",
            "cognitive_scope",
            "cognitive_trace",
            "cognitive_check",
            "focus_mode",
            "working_memory",
            "explain_step",
            "profile",
            "cognitive_lint",
            "cognitive_report",
            "cognitive_export",
            "focus",
        ]

        # Check for Sona keywords
        for keyword in sona_keywords:
            if keyword in code:
                return True

        # Check for Sona-style syntax patterns
        sona_patterns = [
            " = [",  # List assignments
            " = {",  # Object assignments
            "let ",  # Variable declarations
            "const ",  # Constant declarations
        ]

        return any(pattern in code for pattern in sona_patterns)

        return False

    @staticmethod
    def _looks_like_legacy_python(code: str) -> bool:
        """Recognize explicit Python-only syntax before compatibility execution."""
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return False
        python_only_nodes = (
            ast.Lambda,
            ast.FunctionDef,
            ast.AsyncFunctionDef,
            ast.ClassDef,
            ast.If,
            ast.For,
            ast.AsyncFor,
            ast.While,
            ast.Try,
            ast.With,
            ast.AsyncWith,
            ast.ListComp,
            ast.SetComp,
            ast.DictComp,
            ast.GeneratorExp,
            ast.Yield,
            ast.YieldFrom,
            ast.Await,
        )
        return any(isinstance(node, python_only_nodes) for node in ast.walk(tree))

    def _execute_sona_code(self, code: str, filename: str = "<string>") -> Any:
        """Execute Sona code using the proper Sona parser"""
        previous_filename = getattr(self, "current_filename", "<unknown>")
        self.current_filename = filename
        # Create parser instance
        parser = SonaParserv090()

        def _fallback(parse_error: Exception):
            diagnostic_id = getattr(
                getattr(parse_error, "diagnostic", None),
                "diagnostic_id",
                None,
            )
            if diagnostic_id in {"SONA-SEM-099", "SONA-PARSE-099"}:
                # Recognized-but-uncertified Sona syntax must never be reinterpreted
                # as Python; doing so could silently give it different semantics.
                raise parse_error
            if self.compatibility_mode == "sona":
                raise parse_error
            if not self._looks_like_legacy_python(code):
                raise parse_error
            warnings.warn(
                "Legacy Python compatibility fallback was used. Migrate to canonical Sona syntax or select compatibility_mode='python' explicitly.",
                FutureWarning,
                stacklevel=2,
            )
            return self.execute_python_like(code, filename)

        # Parse Sona code into AST nodes
        try:
            ast_nodes = parser.parse(code, filename)
        except Exception as e:
            try:
                return _fallback(e)
            finally:
                self.current_filename = previous_filename

        if ast_nodes is None:
            try:
                return _fallback(SonaRuntimeError(f"Failed to parse Sona code in {filename}"))
            finally:
                self.current_filename = previous_filename

        try:
            # Execute AST nodes (runtime errors should NOT trigger Python fallback)
            result = None
            for node in ast_nodes:
                if hasattr(node, "execute"):
                    result = node.execute(self)
                elif hasattr(node, "evaluate"):
                    result = node.evaluate(self)
                else:
                    # Handle raw values or simple nodes
                    result = self._handle_simple_node(node)

            return result
        finally:
            self.current_filename = previous_filename

    def _handle_simple_node(self, node) -> Any:
        """Handle simple AST nodes that don't have execute/evaluate methods"""
        if hasattr(node, "value"):
            return node.value
        elif isinstance(node, (int, float, str, bool)):
            return node
        raise SonaRuntimeError(
            "The parser produced an uncertified runtime object; source was not executed.",
            diagnostic_id="SONA-PARSE-099",
        )

    def execute_python_like(self, code: str, filename: str = "<string>") -> Any:
        """Execute source through the explicit legacy Python compatibility path."""
        try:
            # Parse as Python AST for now
            tree = ast.parse(code, filename=filename)
            return self.execute_ast_node(tree)
        except SyntaxError as e:
            raise SonaRuntimeError(f"Syntax error in {filename}: {e}") from e

    def execute(self, tree) -> Any:
        """Execute a parse tree (main entry point for CLI)"""
        try:
            # Raw parser objects are infrastructure defects, never executable source.
            if hasattr(tree, "pretty"):
                raise SonaRuntimeError(
                    "Raw parser trees cannot be executed.",
                    diagnostic_id="SONA-PARSE-099",
                )
            elif hasattr(tree, "data"):
                raise SonaRuntimeError(
                    "Raw parser nodes cannot be executed.",
                    diagnostic_id="SONA-PARSE-099",
                )
            elif isinstance(tree, str):
                return self.interpret(tree)
            else:
                # Assume it's an AST node
                return self.execute_ast_node(tree)
        except Exception as e:
            if isinstance(e, SonaError):
                raise
            if self.debug_mode:
                traceback.print_exc()
            message = self._explain_exception(e)
            self._restore_focus_after_error()
            err = SonaRuntimeError(message)
            err._sona_explained = True
            raise err from e

    def execute_ast_node(self, node: ast.AST) -> Any:
        """Execute an AST node"""
        if isinstance(node, ast.Module):
            result = None
            for stmt in node.body:
                result = self.execute_ast_node(stmt)
            return result

        elif isinstance(node, ast.Expr):
            return self.execute_ast_node(node.value)

        elif isinstance(node, ast.Assign):
            value = self.execute_ast_node(node.value)
            for target in node.targets:
                if isinstance(target, ast.Name):
                    self.memory.set_variable(target.id, value)
                else:
                    raise SonaRuntimeError(f"Unsupported assignment target: {type(target)}")
            return value

        elif isinstance(node, ast.AugAssign):
            # Augmented assignment (+=, -=, etc.)
            if isinstance(node.target, ast.Name):
                current_value = self.memory.get_variable(node.target.id)
                new_value = self.execute_ast_node(node.value)
                result = self._execute_binary_op(node.op, current_value, new_value)
                self.memory.set_variable(node.target.id, result)
                return result
            else:
                raise SonaRuntimeError(
                    f"Unsupported augmented assignment target: {type(node.target)}"
                )

        elif isinstance(node, ast.Name):
            return self.memory.get_variable(node.id)

        elif isinstance(node, ast.Constant):
            return node.value

        elif isinstance(node, ast.BinOp):
            left = self.execute_ast_node(node.left)
            right = self.execute_ast_node(node.right)
            return self._execute_binary_op(node.op, left, right)

        elif isinstance(node, ast.BoolOp):
            # Handle 'and' / 'or' boolean operations
            if isinstance(node.op, ast.And):
                result = True
                for value in node.values:
                    result = self.execute_ast_node(value)
                    if not result:
                        return result  # Short-circuit
                return result
            elif isinstance(node.op, ast.Or):
                result = False
                for value in node.values:
                    result = self.execute_ast_node(value)
                    if result:
                        return result  # Short-circuit
                return result
            else:
                raise SonaRuntimeError(f"Unsupported BoolOp: {type(node.op)}")

        elif isinstance(node, ast.Compare):
            left = self.execute_ast_node(node.left)
            # For chained comparisons like a < b < c, we need to check each pair
            # and track both the boolean result AND the right operand
            current_left = left
            for op, comparator in zip(node.ops, node.comparators, strict=False):
                right = self.execute_ast_node(comparator)
                cmp_result = self._execute_compare_op(op, current_left, right)
                if not cmp_result:
                    return False  # Short-circuit: comparison failed
                current_left = right  # For chained comparisons: a < b < c
            return True  # All comparisons passed

        elif isinstance(node, ast.List):
            return [self.execute_ast_node(elt) for elt in node.elts]

        elif isinstance(node, ast.Subscript):
            value = self.execute_ast_node(node.value)
            index = self.execute_ast_node(node.slice)
            if is_python_globals_mapping(value):
                from .stdlib.native_bridge import NativeBridge

                return NativeBridge._deny_unbound_fs_attribute("module_globals")
            return value[index]

        elif isinstance(node, ast.Dict):
            result = {}
            for key, value in zip(node.keys, node.values, strict=False):
                key_val = self.execute_ast_node(key)
                value_val = self.execute_ast_node(value)
                result[key_val] = value_val
            return result

        elif isinstance(node, ast.Call):
            func = self.execute_ast_node(node.func)
            if is_python_globals_mapping(getattr(func, "__self__", None)):
                from .stdlib.native_bridge import NativeBridge

                return NativeBridge._deny_unbound_fs_attribute("module_globals")
            if self.safe_mode and is_unwrapped_native_fs_callable(func):
                from .stdlib.native_bridge import NativeBridge

                return NativeBridge._deny_unbound_fs_attribute("unwrapped_callable")
            args = [self.execute_ast_node(arg) for arg in node.args]
            _reject_filesystem_globals_arguments(args)

            if callable(func):
                return func(*args)
            elif isinstance(func, SonaFunction):
                return func.call(args)
            else:
                raise SonaRuntimeError(
                    f"'{func}' is not callable", diagnostic_id="SONA-RUNTIME-002"
                )

        elif isinstance(node, ast.If):
            condition = self.execute_ast_node(node.test)
            if condition:
                return self.execute_block(node.body)
            elif node.orelse:
                return self.execute_block(node.orelse)
            return None

        elif isinstance(node, ast.For):
            iterable = self.execute_ast_node(node.iter)
            _reject_filesystem_globals_value(iterable)
            result = None
            try:
                for item in iterable:
                    if isinstance(node.target, ast.Name):
                        self.memory.set_variable(node.target.id, item)
                    try:
                        result = self.execute_block(node.body)
                    except ContinueException:
                        continue
                    except BreakException:
                        break
            except BreakException:
                pass
            return result

        elif isinstance(node, ast.While):
            result = None
            try:
                while self.execute_ast_node(node.test):
                    try:
                        result = self.execute_block(node.body)
                    except ContinueException:
                        continue
                    except BreakException:
                        break
            except BreakException:
                pass
            return result

        elif hasattr(ast, "Repeat") and isinstance(node, ast.Repeat):
            # Handle repeat N times { ... } construct
            # This is a custom AST node that may come from Lark parser
            count = self.execute_ast_node(node.count)
            result = None
            try:
                for _ in range(int(count)):
                    try:
                        result = self.execute_block(node.body)
                    except ContinueException:
                        continue
                    except BreakException:
                        break
            except BreakException:
                pass
            return result

        elif isinstance(node, ast.FunctionDef):
            params = [arg.arg for arg in node.args.args]
            func = SonaFunction(node.name, params, None, None, node.body, self)
            self.functions[node.name] = func
            self.memory.set_variable(node.name, func)
            return func

        elif isinstance(node, ast.Lambda):
            params = [arg.arg for arg in node.args.args]
            # Create anonymous function with lambda body
            lambda_func = SonaFunction(
                name=f"<lambda_{id(node)}>",
                parameters=params,
                varargs_param=None,
                default_values=None,
                body=[ast.Return(value=node.body)],  # Wrap lambda body in return
                interpreter=self,
            )
            return lambda_func

        elif isinstance(node, ast.Return):
            if node.value:
                return self.execute_ast_node(node.value)
            return None

        elif isinstance(node, ast.Break):
            raise BreakException()

        elif isinstance(node, ast.Continue):
            raise ContinueException()

        elif isinstance(node, ast.Attribute):
            obj = self.execute_ast_node(node.value)
            if (
                node.attr.startswith("_")
                and (is_native_fs_callable(obj) or is_legacy_fs_callable(obj))
                or (
                    node.attr.startswith("_")
                    and isinstance(obj, ModuleType)
                    and getattr(obj, "__sona_display_name__", None) == "fs"
                )
            ):
                from .stdlib.native_bridge import NativeBridge

                return NativeBridge._deny_unbound_fs_attribute(node.attr)
            if is_python_globals_mapping(obj):
                from .stdlib.native_bridge import NativeBridge

                return NativeBridge._deny_unbound_fs_attribute("module_globals")
            if self.safe_mode and node.attr.startswith("_"):
                from .stdlib.native_bridge import NativeBridge

                return NativeBridge._deny_unbound_fs_attribute(node.attr)
            return getattr(obj, node.attr)

        elif isinstance(node, ast.ListComp):
            # List comprehension: [expr for target in iter if condition]
            result = []
            iterable = self.execute_ast_node(node.generators[0].iter)
            _reject_filesystem_globals_value(iterable)
            for item in iterable:
                # Set the target variable
                if isinstance(node.generators[0].target, ast.Name):
                    old_value = None
                    var_name = node.generators[0].target.id
                    # Save old value if it exists
                    if self.memory.has_variable(var_name):
                        old_value = self.memory.get_variable(var_name)

                    self.memory.set_variable(var_name, item)

                    # Check conditions
                    include = True
                    for condition in node.generators[0].ifs:
                        if not self.execute_ast_node(condition):
                            include = False
                            break

                    # Add to result if conditions met
                    if include:
                        result.append(self.execute_ast_node(node.elt))

                    # Restore old value or remove variable
                    if old_value is not None:
                        self.memory.set_variable(var_name, old_value)
                    elif self.memory.has_variable(var_name):
                        # Note: This is simplified - proper scope handling needed
                        pass
            return result

        elif isinstance(node, ast.JoinedStr):
            # f-string support
            result = ""
            for value in node.values:
                if isinstance(value, ast.Constant):
                    result += str(value.value)
                elif isinstance(value, ast.FormattedValue):
                    formatted_val = self.execute_ast_node(value.value)
                    _reject_filesystem_globals_value(formatted_val)
                    result += str(formatted_val)
                else:
                    result += str(self.execute_ast_node(value))
            return result

        else:
            raise SonaRuntimeError(f"Unsupported AST node type: {type(node)}")

    def execute_python_block(self, statements: list[ast.AST]) -> Any:
        """Execute a block of Python AST statements"""
        result = None
        for stmt in statements:
            result = self.execute_ast_node(stmt)
        return result

    def _execute_binary_op(self, op: ast.operator, left: Any, right: Any) -> Any:
        """Execute a binary operation"""
        if isinstance(op, ast.Add):
            return left + right
        elif isinstance(op, ast.Sub):
            return left - right
        elif isinstance(op, ast.Mult):
            return left * right
        elif isinstance(op, ast.Div):
            return left / right
        elif isinstance(op, ast.Mod):
            return left % right
        elif isinstance(op, ast.Pow):
            return left**right
        else:
            raise SonaRuntimeError(f"Unsupported binary operator: {type(op)}")

    def _execute_compare_op(self, op: ast.cmpop, left: Any, right: Any) -> bool:
        """Execute a comparison operation"""
        if isinstance(op, ast.Eq):
            return left == right
        elif isinstance(op, ast.NotEq):
            return left != right
        elif isinstance(op, ast.Lt):
            return left < right
        elif isinstance(op, ast.LtE):
            return left <= right
        elif isinstance(op, ast.Gt):
            return left > right
        elif isinstance(op, ast.GtE):
            return left >= right
        elif isinstance(op, ast.Is):
            return left is right
        elif isinstance(op, ast.IsNot):
            return left is not right
        elif isinstance(op, ast.In):
            return left in right
        elif isinstance(op, ast.NotIn):
            return left not in right
        else:
            raise SonaRuntimeError(f"Unsupported comparison operator: {type(op)}")

    def evaluate(self, expression: str) -> Any:
        """
        Evaluate a single Sona expression

        Args:
            expression: The expression to evaluate

        Returns:
            The result of the evaluation
        """
        try:
            # Parse as expression
            tree = ast.parse(expression, mode="eval")
            return self.execute_ast_node(tree.body)
        except Exception as e:
            raise SonaRuntimeError(f"Evaluation error: {e}") from e

    def execute_statement(self, statement: str) -> Any:
        """
        Execute a single Sona statement

        Args:
            statement: The statement to execute

        Returns:
            The result of the execution
        """
        return self.interpret(statement)

    def execute_file(self, filepath: str) -> Any:
        """
        Execute a Sona file

        Args:
            filepath: Path to the Sona file

        Returns:
            The result of the file execution
        """
        path = Path(filepath)
        if not path.exists():
            raise SonaRuntimeError(f"File not found: {filepath}")

        try:
            with open(filepath, encoding="utf-8-sig") as f:
                code = f.read()
            return self.interpret(code, filename=filepath)
        except Exception as e:
            raise SonaRuntimeError(f"Error executing file {filepath}: {e}") from e

    def set_variable(self, name: str, value: Any, global_scope: bool = False):
        """Set a variable in the interpreter"""
        self.memory.set_variable(name, value, global_scope)

    def get_variable(self, name: str) -> Any:
        """Get a variable from the interpreter"""
        return self.memory.get_variable(name)

    def has_variable(self, name: str) -> bool:
        """Check if a variable exists"""
        return self.memory.has_variable(name)

    def enable_ai(self):
        """Enable AI assistance features"""
        self.ai_enabled = True

    def disable_ai(self):
        """Disable AI assistance features"""
        self.ai_enabled = False

    def enable_debug(self):
        """Enable debug mode"""
        self.debug_mode = True

    def disable_debug(self):
        """Disable debug mode"""
        self.debug_mode = False

    def _enter_focus_block(self, meta: dict[str, Any]) -> dict[str, Any]:
        """Enter a focus block, tightening diagnostics and enabling trace."""
        monitor = getattr(self, "cognitive_monitor", None)
        state = {
            "suppress_diagnostics": self.suppress_diagnostics,
            "auto_ai_suggestions_enabled": self.auto_ai_suggestions_enabled,
            "focus_block_active": self.focus_block_active,
            "trace_enabled": monitor.trace_enabled if monitor else None,
            "pushed_scope": False,
        }
        self.focus_block_stack.append(state)
        self.focus_block_active = True
        self.suppress_diagnostics = True
        self.auto_ai_suggestions_enabled = False

        if monitor:
            monitor.trace_enabled = True
            name = meta.get("task") or meta.get("name") or meta.get("goal") or "focus"
            scope_meta = dict(meta)
            scope_meta.setdefault("focus", True)
            monitor.push_scope(name=name, meta=scope_meta)
            state["pushed_scope"] = True

        return state

    def _exit_focus_block(self, state: dict[str, Any], *, error: bool = False) -> None:
        """Exit a focus block and restore prior runtime settings."""
        monitor = getattr(self, "cognitive_monitor", None)
        if self.focus_block_stack:
            if self.focus_block_stack[-1] is state:
                self.focus_block_stack.pop()
            else:
                try:
                    self.focus_block_stack.remove(state)
                except ValueError:
                    pass
        if monitor and state.get("pushed_scope"):
            monitor.pop_scope()
        if state.get("trace_enabled") is not None and monitor:
            monitor.trace_enabled = state["trace_enabled"]
        if error:
            self._pending_focus_restore = state
            return
        self.suppress_diagnostics = state.get("suppress_diagnostics", False)
        self.auto_ai_suggestions_enabled = state.get("auto_ai_suggestions_enabled", True)
        self.focus_block_active = state.get("focus_block_active", False)

    def _restore_focus_after_error(self) -> None:
        """Restore focus block settings after an error is explained."""
        state = self._pending_focus_restore
        if not state:
            return
        self.suppress_diagnostics = state.get("suppress_diagnostics", False)
        self.auto_ai_suggestions_enabled = state.get("auto_ai_suggestions_enabled", True)
        self.focus_block_active = state.get("focus_block_active", False)
        self._pending_focus_restore = None

    def reset(self):
        """Deterministically discard state while preserving configured limits."""
        options = dict(self._init_options)
        self.close()
        self.__init__(**options)

    def close(self) -> None:
        """Release optional runtime resources and clear transient execution state."""
        if self._closed:
            return
        store = getattr(self, "runtime_memory_store", None)
        close = getattr(store, "close", None)
        if callable(close):
            close()
        self.memory.local_scopes.clear()
        self.memory.call_stack.clear()
        self._call_depth = 0
        self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, _exc_type, _exc, _traceback):
        self.close()
        return False

    def get_state(self) -> dict[str, Any]:
        """Get the current interpreter state"""
        return {
            "variables": dict(self.memory.global_scope),
            "functions": list(self.functions.keys()),
            "modules": list(self.modules.keys()),
            "ai_enabled": self.ai_enabled,
            "debug_mode": self.debug_mode,
        }

    # Cognitive AI Built-in Functions

    def _cognitive_think(self, prompt: str) -> dict[str, Any]:
        """Built-in cognitive thinking function"""
        self.current_context = prompt
        session_time = time.time() - self.session_start_time

        # Provide compatible parameters for both real and placeholder
        try:
            analysis = self.cognitive_assistant.analyze_working_memory(
                current_task=prompt, context=self.current_context
            )
        except TypeError:
            # Fallback for placeholder or different interface
            analysis = self.cognitive_assistant.analyze_working_memory()

        return {
            "thought": prompt,
            "cognitive_analysis": analysis,
            "timestamp": time.time(),
            "session_duration": session_time,
        }

    def _cognitive_remember(self, key: str, value: Any = None) -> Any:
        """Built-in cognitive memory function"""
        memory_key = f"_cognitive_memory_{key}"

        if value is not None:
            # Store memory
            self.memory.set_variable(memory_key, value, global_scope=True)
            return {"action": "stored", "key": key, "value": value, "timestamp": time.time()}
        else:
            # Retrieve memory
            try:
                stored_value = self.memory.get_variable(memory_key)
                return stored_value
            except NameError:
                return {
                    "action": "not_found",
                    "key": key,
                    "message": f"No memory found for key '{key}'",
                }

    def _cognitive_focus(self, task_description: str) -> dict[str, Any]:
        """Built-in cognitive focus function"""
        session_time = time.time() - self.session_start_time

        # Provide compatible parameters for both real and placeholder
        try:
            # Real CognitiveAssistant expects typing_data
            typing_data = [{"timestamp": time.time(), "chars": len(task_description)}]
            hyperfocus_analysis = self.cognitive_assistant.detect_hyperfocus(typing_data)
        except TypeError:
            hyperfocus_analysis = self.cognitive_assistant.detect_hyperfocus()

        try:
            executive_analysis = self.cognitive_assistant.analyze_executive_function(
                task_description
            )
        except TypeError:
            executive_analysis = self.cognitive_assistant.analyze_executive_function()

        return {
            "task": task_description,
            "hyperfocus_state": hyperfocus_analysis,
            "executive_function": executive_analysis,
            "focus_timestamp": time.time(),
            "session_duration": session_time,
        }

    def _cognitive_analyze_load(self) -> dict[str, Any]:
        """Built-in cognitive load analysis function"""
        session_time = time.time() - self.session_start_time

        # Provide compatible parameters for both real and placeholder
        try:
            memory_analysis = self.cognitive_assistant.analyze_working_memory(
                current_task=self.current_context or "General analysis",
                context=f"Session: {session_time:.1f}s, "
                f"Vars: {len(self.memory.global_scope)}, "
                f"Funcs: {len(self.functions)}",
            )
        except TypeError:
            memory_analysis = self.cognitive_assistant.analyze_working_memory()

        return {
            "cognitive_load": memory_analysis.get("cognitive_load", "medium"),
            "working_memory_analysis": memory_analysis,
            "session_metrics": {
                "duration": session_time,
                "scope_depth": len(self.memory.local_scopes),
                "variables": len(self.memory.global_scope),
                "functions": len(self.functions),
                "modules": len(self.modules),
            },
            "recommendations": memory_analysis.get("suggestions", []),
            "timestamp": time.time(),
        }

    # AI-Native Language Features (Day 3B)

    # REAL AI IMPLEMENTATION METHODS - NO MOCKS
    def _setup_real_ai_provider(self):
        """Initialize Sona's bundled optional real-provider adapter."""
        self.real_ai = None
        try:
            from .ai.real_ai_provider import REAL_AI_PROVIDER

            self.real_ai = REAL_AI_PROVIDER
        except Exception:
            # Optional provider setup must fail closed without leaking details
            # or importing a same-named module from the caller's environment.
            self.real_ai = None

    def _ai_provider_failure_message(self) -> str:
        return localize_message(
            "ai.providerFailure",
            "The selected AI provider request failed; check its configuration. "
            "Sensitive details are withheld.",
        )

    def _real_ai_complete(self, code_context: str) -> str:
        """REAL AI code completion - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                response = self.real_ai.ai_complete(code_context)
                # Providers may return a string directly or a response object.
                if isinstance(response, str):
                    return response
                elif hasattr(response, "content"):
                    return response.content
                else:
                    return str(response)
            except Exception:
                return f"# {self._ai_provider_failure_message()}"
        else:
            return f"# {self._ai_provider_failure_message()}"

    def _real_ai_explain(self, code_snippet: str, level: str = "intermediate") -> str:
        """REAL AI code explanation - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                response = self.real_ai.ai_explain(code_snippet, level)
                # Providers may return a string directly or a response object.
                if isinstance(response, str):
                    return response
                elif hasattr(response, "content"):
                    return response.content
                else:
                    return str(response)
            except Exception:
                return self._ai_provider_failure_message()
        else:
            return self._ai_provider_failure_message()

    def _real_ai_debug(self, error_context: str, code: str = "") -> str:
        """REAL AI debugging assistance - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                response = self.real_ai.ai_debug(error_context, code)
                return response.content
            except Exception:
                return self._ai_provider_failure_message()
        else:
            return self._ai_provider_failure_message()

    def _real_ai_generate_code(self, description: str) -> dict[str, Any]:
        """REAL AI code generation - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                prompt = f"Generate Python code for: {description}"
                response = self.real_ai.ai_complete(prompt)
                return {
                    "description": description,
                    "generated_code": response.content,
                    "source": "REAL_AI",
                    "cost_usd": response.cost_usd,
                    "tokens_used": response.tokens_used,
                    "timestamp": time.time(),
                    # Model output is an untrusted proposal. This helper does
                    # not validate code or authorize execution.
                    "ready_to_execute": False,
                }
            except Exception:
                failure = self._ai_provider_failure_message()
                return {
                    "description": description,
                    "generated_code": f"# {failure}",
                    "source": "error",
                    "error": failure,
                    "timestamp": time.time(),
                    "ready_to_execute": False,
                }
        else:
            return {
                "description": description,
                "generated_code": f"# {self._ai_provider_failure_message()}",
                "source": "error",
                "timestamp": time.time(),
                "ready_to_execute": False,
            }

    def _real_ai_complete_function(self, signature: str, description: str = "") -> dict[str, Any]:
        """REAL AI function completion - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                prompt = f"Complete this Python function:\n{signature}\n# {description}"
                response = self.real_ai.ai_complete(prompt)
                return {
                    "signature": signature,
                    "description": description,
                    "complete_function": response.content,
                    "source": "REAL_AI",
                    "cost_usd": response.cost_usd,
                    "tokens_used": response.tokens_used,
                    "timestamp": time.time(),
                }
            except Exception:
                failure = self._ai_provider_failure_message()
                return {
                    "signature": signature,
                    "description": description,
                    "complete_function": f"# {failure}",
                    "source": "error",
                    "error": failure,
                    "timestamp": time.time(),
                }
        else:
            return {
                "signature": signature,
                "description": description,
                "complete_function": f"# {self._ai_provider_failure_message()}",
                "source": "error",
                "timestamp": time.time(),
            }

    def _real_ai_explain_code(self, code: str, level: str = "intermediate") -> dict[str, Any]:
        """REAL AI code explanation - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                response = self.real_ai.ai_explain(code, level)
                return {
                    "code": code,
                    "explanation": response.content,
                    "level": level,
                    "source": "REAL_AI",
                    "cost_usd": response.cost_usd,
                    "tokens_used": response.tokens_used,
                    "timestamp": time.time(),
                }
            except Exception:
                failure = self._ai_provider_failure_message()
                return {
                    "code": code,
                    "explanation": failure,
                    "level": level,
                    "source": "error",
                    "error": failure,
                    "timestamp": time.time(),
                }
        else:
            return {
                "code": code,
                "explanation": self._ai_provider_failure_message(),
                "level": level,
                "source": "error",
                "timestamp": time.time(),
            }

    def _real_ai_suggest_improvements(self, code: str) -> dict[str, Any]:
        """REAL AI code improvement suggestions - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                prompt = f"Suggest improvements for this Python code:\n{code}"
                response = self.real_ai.ai_complete(prompt)
                return {
                    "original_code": code,
                    "suggestions": response.content,
                    "source": "REAL_AI",
                    "cost_usd": response.cost_usd,
                    "tokens_used": response.tokens_used,
                    "timestamp": time.time(),
                }
            except Exception:
                failure = self._ai_provider_failure_message()
                return {
                    "original_code": code,
                    "suggestions": failure,
                    "source": "error",
                    "error": failure,
                    "timestamp": time.time(),
                }
        else:
            return {
                "original_code": code,
                "suggestions": self._ai_provider_failure_message(),
                "source": "error",
                "timestamp": time.time(),
            }

    # Week 2: Advanced AI Programming Constructs
    def _real_ai_reason(self, problem: str, steps: int = 3) -> str:
        """REAL AI multi-step reasoning - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                response = self.real_ai.ai_reason(problem, steps)
                return str(response)
            except Exception:
                return self._ai_provider_failure_message()
        else:
            return self._ai_provider_failure_message()

    def _real_ai_refactor(self, code: str, goal: str = "optimize") -> str:
        """REAL AI code refactoring - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                response = self.real_ai.ai_refactor(code, goal)
                return str(response)
            except Exception:
                return self._ai_provider_failure_message()
        else:
            return self._ai_provider_failure_message()

    def _real_ai_test(self, function: str, test_type: str = "unit") -> str:
        """REAL AI test generation - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                response = self.real_ai.ai_test(function, test_type)
                return str(response)
            except Exception:
                return self._ai_provider_failure_message()
        else:
            return self._ai_provider_failure_message()

    def _real_ai_analyze(self, code: str, focus: str = "quality") -> str:
        """REAL AI code analysis - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                response = self.real_ai.ai_analyze(code, focus)
                return str(response)
            except Exception:
                return self._ai_provider_failure_message()
        else:
            return self._ai_provider_failure_message()

    def _real_ai_generate(self, specification: str, language: str = "python") -> str:
        """REAL AI spec-to-code generation - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                response = self.real_ai.ai_generate(specification, language)
                return str(response)
            except Exception:
                return self._ai_provider_failure_message()
        else:
            return self._ai_provider_failure_message()

    def _real_ai_simplify(self, text: str) -> str:
        """REAL AI text simplification - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                response = self.real_ai.ai_simplify(text)
                return str(response)
            except Exception:
                return self._ai_provider_failure_message()
        else:
            return self._ai_provider_failure_message()

    # Week 3: AI-Enhanced Development Environment Integration
    def _real_ai_context(self, code: str, file_path: str = "") -> str:
        """REAL AI code context understanding - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                response = self.real_ai.ai_context(code, file_path)
                return str(response)
            except Exception:
                return self._ai_provider_failure_message()
        else:
            return self._ai_provider_failure_message()

    def _real_ai_suggest(self, code: str, cursor_position: int = 0) -> str:
        """REAL AI code suggestions - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                response = self.real_ai.ai_suggest(code, cursor_position)
                return str(response)
            except Exception:
                return self._ai_provider_failure_message()
        else:
            return self._ai_provider_failure_message()

    def _real_ai_document(self, code: str, style: str = "google") -> str:
        """REAL AI documentation generation - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                response = self.real_ai.ai_document(code, style)
                return str(response)
            except Exception:
                return self._ai_provider_failure_message()
        else:
            return self._ai_provider_failure_message()

    def _real_ai_optimize(self, code: str, focus: str = "performance") -> str:
        """REAL AI optimization recommendations - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                response = self.real_ai.ai_optimize(code, focus)
                return str(response)
            except Exception:
                return self._ai_provider_failure_message()
        else:
            return self._ai_provider_failure_message()

    def _real_ai_security(self, code: str, framework: str = "general") -> str:
        """REAL AI security analysis - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                response = self.real_ai.ai_security(code, framework)
                return str(response)
            except Exception:
                return self._ai_provider_failure_message()
        else:
            return self._ai_provider_failure_message()

    def _real_ai_mentor(self, question: str, level: str = "beginner") -> str:
        """REAL AI mentoring assistance - NO MOCKS"""
        if not hasattr(self, "real_ai"):
            self._setup_real_ai_provider()

        if self.real_ai:
            try:
                response = self.real_ai.ai_mentor(question, level)
                return str(response)
            except Exception:
                return self._ai_provider_failure_message()
        else:
            return self._ai_provider_failure_message()

    def _ai_complete_function(self, signature: str, description: str = "") -> dict[str, Any]:
        """AI-powered function completion"""
        try:
            if hasattr(self.cognitive_assistant, "gpt2") and self.cognitive_assistant.gpt2:
                prompt = f"Complete this Python function:\n{signature}\n    # {description}\n    "
                completion = self.cognitive_assistant.gpt2.generate_completion(
                    prompt, max_new_tokens=80, temperature=0.2
                )

                # Ensure completion is a string
                if isinstance(completion, list):
                    completion = " ".join(str(x) for x in completion)
                elif not isinstance(completion, str):
                    completion = str(completion)

                # Clean and format the completion
                lines = completion.split("\n")
                body_lines = []
                for line in lines:
                    if line.strip():
                        body_lines.append(f"    {line.strip()}")
                    if len(body_lines) >= 8:
                        break

                complete_function = f"{signature}\n" + "\n".join(body_lines)
            else:
                complete_function = (
                    f"{signature}\n    # {description}\n"
                    f"    # TODO: Implement function body\n"
                    f"    pass"
                )

            return {
                "signature": signature,
                "description": description,
                "complete_function": complete_function,
                "source": "AI" if hasattr(self.cognitive_assistant, "gpt2") else "template",
                "timestamp": time.time(),
            }

        except Exception as e:
            return {
                "signature": signature,
                "description": description,
                "complete_function": f"{signature}\n    # Error: {e}\n    pass",
                "source": "error",
                "error": str(e),
                "timestamp": time.time(),
            }

    def _ai_explain_code(self, code: str) -> dict[str, Any]:
        """AI-powered code explanation in natural language"""
        try:
            if hasattr(self.cognitive_assistant, "gpt2") and self.cognitive_assistant.gpt2:
                prompt = f"Explain this Python code in simple terms:\n\n{code}\n\nExplanation:"
                explanation = self.cognitive_assistant.gpt2.generate_completion(
                    prompt, max_new_tokens=80, temperature=0.3
                )

                # Ensure explanation is a string
                if isinstance(explanation, list):
                    explanation = " ".join(str(x) for x in explanation)
                elif not isinstance(explanation, str):
                    explanation = str(explanation)

                # Clean up explanation
                explanation = explanation.strip()
                if len(explanation) > 200:
                    explanation = explanation[:200] + "..."
            else:
                # Simple pattern-based explanation for fallback
                lines = code.split("\n")
                elements = []
                for line in lines:
                    line = line.strip()
                    if line.startswith("def "):
                        elements.append("defines a function")
                    elif line.startswith("for "):
                        elements.append("loops through items")
                    elif line.startswith("if "):
                        elements.append("checks a condition")
                    elif "=" in line and not line.startswith("#"):
                        elements.append("assigns a value")

                explanation = f"This code {', '.join(elements[:3])}"
                if len(elements) > 3:
                    explanation += " and more"
                explanation += "."

            return {
                "code": code,
                "explanation": explanation,
                "source": "AI" if hasattr(self.cognitive_assistant, "gpt2") else "pattern",
                "timestamp": time.time(),
                "clarity_level": "beginner",
            }

        except Exception as e:
            return {
                "code": code,
                "explanation": f"Unable to explain code: {e}",
                "source": "error",
                "error": str(e),
                "timestamp": time.time(),
                "clarity_level": "unknown",
            }

    def _ai_suggest_improvements(self, code: str) -> dict[str, Any]:
        """AI-powered code improvement suggestions"""
        try:
            suggestions = []

            # Basic pattern-based suggestions (always available)
            lines = code.split("\n")
            for i, line in enumerate(lines):
                line = line.strip()
                if len(line) > 100:
                    suggestions.append(f"Line {i + 1}: Consider breaking long line for readability")
                if "TODO" in line or "FIXME" in line:
                    suggestions.append(f"Line {i + 1}: Complete the TODO item")
                if line.count("(") != line.count(")"):
                    suggestions.append(f"Line {i + 1}: Check parentheses balance")

            # AI-powered suggestions if available
            if hasattr(self.cognitive_assistant, "gpt2") and self.cognitive_assistant.gpt2:
                prompt = f"Suggest improvements for this Python code:\n\n{code}\n\nSuggestions:"
                ai_suggestions = self.cognitive_assistant.gpt2.generate_completion(
                    prompt, max_new_tokens=60, temperature=0.4
                )

                # Ensure ai_suggestions is a string
                if isinstance(ai_suggestions, list):
                    ai_suggestions = " ".join(str(x) for x in ai_suggestions)
                elif not isinstance(ai_suggestions, str):
                    ai_suggestions = str(ai_suggestions)

                # Parse AI suggestions
                ai_lines = ai_suggestions.strip().split("\n")
                for line in ai_lines[:3]:  # Limit to 3 AI suggestions
                    if line.strip() and len(line.strip()) > 10:
                        suggestions.append(f"AI: {line.strip()}")

            return {
                "code": code,
                "suggestions": suggestions[:5],  # Limit total suggestions
                "improvement_areas": ["readability", "performance", "style"],
                "source": "hybrid",
                "timestamp": time.time(),
                "priority": "medium",
            }

        except Exception as e:
            return {
                "code": code,
                "suggestions": [f"Error analyzing code: {e}"],
                "improvement_areas": ["unknown"],
                "source": "error",
                "error": str(e),
                "timestamp": time.time(),
                "priority": "low",
            }

    # Cognitive Programming Constructs (Day 3B)

    def _cognitive_when_confused(self, explanation: str) -> dict[str, Any]:
        """Cognitive clarity assistance when confused"""
        try:
            clarity_response = {
                "confusion_noted": explanation,
                "timestamp": time.time(),
                "assistance_provided": [],
                "next_steps": [],
            }

            # Analyze the confusion and provide assistance
            if hasattr(self.cognitive_assistant, "gpt2") and self.cognitive_assistant.gpt2:
                prompt = f"Help clarify this programming confusion: {explanation}\n\nClarification:"
                clarification = self.cognitive_assistant.gpt2.generate_completion(
                    prompt, max_new_tokens=60, temperature=0.3
                )
                clarity_response["assistance_provided"].append(f"AI: {clarification.strip()}")

            # Provide structured next steps
            clarity_response["next_steps"] = [
                "Break down the problem into smaller parts",
                "Look for examples of similar code patterns",
                "Try explaining the problem out loud",
                "Consider asking for help or reviewing documentation",
            ]

            # Log confusion for learning
            confusion_key = f"_confusion_{int(time.time())}"
            self.memory.set_variable(
                confusion_key,
                {
                    "explanation": explanation,
                    "timestamp": time.time(),
                    "context": self.current_context,
                },
                global_scope=True,
            )

            return clarity_response

        except Exception as e:
            return {
                "confusion_noted": explanation,
                "assistance_provided": [f"Error providing assistance: {e}"],
                "next_steps": ["Try a different approach", "Seek help"],
                "timestamp": time.time(),
                "error": str(e),
            }

    def _cognitive_break_if_overwhelmed(self) -> dict[str, Any]:
        """Automatic cognitive load management and break suggestion"""
        try:
            # Analyze current cognitive load
            load_analysis = self._cognitive_analyze_load()

            current_load = load_analysis["cognitive_load"]
            session_duration = load_analysis["session_metrics"]["duration"]

            # Determine if a break is needed
            break_needed = False
            break_reason = ""

            if current_load in ["high", "very_high"]:
                break_needed = True
                break_reason = "High cognitive load detected"
            elif session_duration > 3600:  # 1 hour
                break_needed = True
                break_reason = "Long session duration"
            elif len(self.memory.global_scope) > 50:
                break_needed = True
                break_reason = "High memory complexity"

            response = {
                "break_recommended": break_needed,
                "reason": break_reason,
                "current_load": current_load,
                "session_duration_minutes": session_duration / 60,
                "timestamp": time.time(),
            }

            if break_needed:
                # Get break suggestions from cognitive assistant
                break_suggestions = self.cognitive_assistant.suggest_break_activity(current_load)
                response["break_suggestions"] = break_suggestions
                response["recommended_break_duration"] = break_suggestions.get(
                    "recommended_duration", 15
                )

                print(f"[INFO] Break recommended: {break_reason}")
                activities = break_suggestions.get("suggested_activities", [])
                print(f"[INFO] Suggested activities: {', '.join(activities[:2])}")

            return response

        except Exception as e:
            return {
                "break_recommended": True,
                "reason": f"Error analyzing load: {e}",
                "break_suggestions": {"suggested_activities": ["Take a short break"]},
                "timestamp": time.time(),
                "error": str(e),
            }

    def _cognitive_simplify_task(self, complex_operation: str) -> dict[str, Any]:
        """AI-powered task decomposition and simplification"""
        try:
            simplified_response = {
                "original_task": complex_operation,
                "simplified_steps": [],
                "estimated_time": 0,
                "complexity_reduction": "medium",
                "timestamp": time.time(),
            }

            # Use cognitive assistant for task breakdown
            try:
                breakdown = self.cognitive_assistant.analyze_executive_function(complex_operation)
                simplified_response["simplified_steps"] = breakdown.get("task_breakdown", [])
                simplified_response["estimated_time"] = breakdown.get("estimated_time", 30)
                simplified_response["support_strategies"] = breakdown.get("support_strategies", [])
            except Exception:
                # Fallback to pattern-based simplification
                steps = []
                if "function" in complex_operation.lower():
                    steps.extend(
                        [
                            "1. Define function signature",
                            "2. Write basic structure",
                            "3. Implement core logic",
                            "4. Add error handling",
                            "5. Test the function",
                        ]
                    )
                elif "class" in complex_operation.lower():
                    steps.extend(
                        [
                            "1. Define class structure",
                            "2. Add __init__ method",
                            "3. Implement core methods",
                            "4. Add properties if needed",
                            "5. Test the class",
                        ]
                    )
                else:
                    steps.extend(
                        [
                            "1. Understand the requirements",
                            "2. Break into smaller parts",
                            "3. Implement each part",
                            "4. Combine and test",
                            "5. Refactor if needed",
                        ]
                    )

                simplified_response["simplified_steps"] = steps
                simplified_response["estimated_time"] = len(steps) * 10

            return simplified_response

        except Exception as e:
            return {
                "original_task": complex_operation,
                "simplified_steps": [
                    "1. Break down the problem",
                    "2. Start with the simplest part",
                    f"3. Handle error: {e}",
                ],
                "estimated_time": 20,
                "timestamp": time.time(),
                "error": str(e),
            }

    def _cognitive_review_progress(self) -> dict[str, Any]:
        """Review session progress and provide insights"""
        try:
            session_duration = time.time() - self.session_start_time

            # Gather session statistics
            stats = {
                "session_duration_minutes": session_duration / 60,
                "variables_created": len(self.memory.global_scope),
                "functions_defined": len(self.functions),
                "current_scope_depth": len(self.memory.local_scopes),
                "cognitive_memories": len(
                    [k for k in self.memory.global_scope if k.startswith("_cognitive_memory_")]
                ),
                "confusion_instances": len(
                    [k for k in self.memory.global_scope if k.startswith("_confusion_")]
                ),
            }

            # Generate insights
            insights = []
            if stats["session_duration_minutes"] > 60:
                insights.append("Long productive session - consider a break soon")
            if stats["functions_defined"] > 3:
                insights.append("Good function organization!")
            if stats["cognitive_memories"] > 0:
                insights.append(f"Stored {stats['cognitive_memories']} insights")
            if stats["confusion_instances"] == 0:
                insights.append("Clear coding session - great focus!")
            elif stats["confusion_instances"] > 3:
                insights.append("Several confusion points - consider simpler approach")

            # AI-powered insights if available
            if hasattr(self.cognitive_assistant, "gpt2") and self.cognitive_assistant.gpt2:
                prompt = (
                    f"Generate programming session insight for: "
                    f"{stats['session_duration_minutes']:.1f} min session, "
                    f"{stats['functions_defined']} functions, "
                    f"{stats['variables_created']} variables\n\nInsight:"
                )
                ai_insight = self.cognitive_assistant.gpt2.generate_completion(
                    prompt, max_new_tokens=40, temperature=0.4
                )
                if ai_insight.strip():
                    insights.append(f"AI: {ai_insight.strip()}")

            return {
                "session_stats": stats,
                "insights": insights,
                "productivity_score": min(
                    10, stats["functions_defined"] * 2 + stats["variables_created"] * 0.1
                ),
                "learning_progress": "steady"
                if stats["confusion_instances"] < 3
                else "challenging",
                "timestamp": time.time(),
                "next_session_tips": [
                    "Set clear goals at the start",
                    "Take breaks when cognitive load is high",
                    "Use the think() function for complex problems",
                ],
            }

        except Exception as e:
            return {
                "session_stats": {"error": str(e)},
                "insights": [f"Error reviewing progress: {e}"],
                "productivity_score": 0,
                "timestamp": time.time(),
                "error": str(e),
            }

    def _advanced_ai_helper_unavailable(
        self, fallback_field: str, fallback_value: str
    ) -> dict[str, Any]:
        return {
            "status": "error",
            "message": localize_message(
                "ai.advancedHelperUnavailable",
                "This advanced AI helper is unavailable in this release. No action was performed.",
            ),
            fallback_field: fallback_value,
        }

    # These legacy names are retained for compatibility, but their optional
    # implementation package is not shipped or declared by this distribution.
    # Report that boundary explicitly instead of importing ambient Python code.
    def _ai_adaptive_learning(self, feedback: str) -> dict[str, Any]:
        return self._advanced_ai_helper_unavailable("fallback_action", "feedback_noted")

    def _ai_meta_cognition(self, task_description: str = "current_task") -> dict[str, Any]:
        return self._advanced_ai_helper_unavailable("fallback_assessment", "self_reflection_needed")

    def _ai_dynamic_context_switching(self, new_context: str) -> dict[str, Any]:
        return self._advanced_ai_helper_unavailable("current_context", self.current_context)

    def _ai_multi_step_reasoning(self, problem_description: str) -> dict[str, Any]:
        return self._advanced_ai_helper_unavailable("fallback_approach", "break_problem_manually")


# Lazily populated by callers that want to cache an interpreter instance.
default_interpreter = None

# Alias for backward compatibility
SonaInterpreter = SonaUnifiedInterpreter

# Export the main classes and functions
__all__ = [
    "SonaInterpreter",
    "SonaUnifiedInterpreter",
    "SonaFunction",
    "SonaMemoryManager",
    "BindingFrame",
    "BindingRecord",
    "SonaRuntimeError",
    "default_interpreter",
]
