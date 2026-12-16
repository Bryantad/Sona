"""Native bridge for .smod wrappers to access Python stdlib glue."""

from __future__ import annotations

import importlib
import weakref

from .errors import StdlibError


_SPECIAL_NATIVE_MODULES = {
    "assert": "native_assertions",
    "stdin": "native_io",
}

_LEGACY_FS_CALLABLES = weakref.WeakSet()


def is_legacy_fs_callable(value) -> bool:
    return value in _LEGACY_FS_CALLABLES

for _accessibility_module in [
    "simplify",
    "breadcrumb",
    "flow",
    "explain",
    "pace",
    "affirm",
    "chunk",
    "timer",
    "noise",
    "tone",
    "readability",
    "linewidth",
    "mirror",
    "chunk_read",
    "contract",
    "boundary",
    "routine",
    "strict",
    "certainty",
    "sensory",
]:
    _SPECIAL_NATIVE_MODULES[_accessibility_module] = "native_accessibility"

for _experimental_accessibility_module in [
    "interrupt",
    "hyperfocus",
    "priority",
    "drift",
    "scaffold",
    "reentry",
    "reward",
    "context",
    "momentum",
    "rotate",
    "start",
    "alias",
    "phonetic",
    "visual",
    "symbol",
    "sequence",
    "memory",
    "contrast",
    "template",
    "spoken",
    "pattern",
    "trace",
    "transition",
    "detail",
    "anchor",
    "overload",
    "mono",
    "system",
    "mastery",
    "shutdown",
    "energy",
    "narrative",
    "journal",
    "adapt",
]:
    _SPECIAL_NATIVE_MODULES[_experimental_accessibility_module] = "native_accessibility_experimental"


class NativeModuleProxy:
    """Expose native module attributes with optional prefix fallback."""

    def __init__(self, module, prefix: str, *, on_missing=None):
        self._module = module
        self._prefix = prefix
        self._on_missing = on_missing

    def __repr__(self) -> str:
        return f"<module '{self._prefix.rstrip('_')}'>"

    def __getattr__(self, name: str):
        if name.startswith("_"):
            raise AttributeError(name)
        if hasattr(self._module, name):
            return getattr(self._module, name)
        prefixed = f"{self._prefix}{name}"
        if hasattr(self._module, prefixed):
            return getattr(self._module, prefixed)
        if self._on_missing is not None:
            return self._on_missing(name)
        raise AttributeError(name)


class NativeBridge:
    """Bridge exposing native stdlib helpers to .smod modules."""

    def __init__(self, module_name: str, *, interpreter=None):
        self._module_name = module_name
        self._interpreter = interpreter
        self._native = self._load_native(module_name)
        self._proxy = NativeModuleProxy(self._native, f"{module_name}_")
        self._safe_fs_proxy = None

    def _safe_fs_active(self) -> bool:
        return self._module_name == "fs" and bool(
            getattr(self._interpreter, "safe_mode", False)
        )

    @staticmethod
    def _deny_unbound_fs_attribute(name: str):
        raise StdlibError(
            "SONA-FS-005",
            "safe mode rejected an unbound filesystem operation",
            operation=f"fs.{name}",
            target=name,
            suggestion="Use a filesystem operation provided by fs.smod that honors runtime capabilities.",
        )

    def _restricted_fs_proxy(self):
        if self._safe_fs_proxy is None:
            factory = getattr(self._native, "build_native_bridge", None)
            if not callable(factory) or self._interpreter is None:
                self._deny_unbound_fs_attribute("<module>")
            bound_filesystem = factory(self._interpreter)
            self._safe_fs_proxy = NativeModuleProxy(
                bound_filesystem,
                "fs_",
                on_missing=self._deny_unbound_fs_attribute,
            )
        return self._safe_fs_proxy

    def _guard_legacy_fs_callable(self, name: str, function):
        """Recheck Safe Mode when a legacy fallback callable is invoked."""

        def invoke(*args, **kwargs):
            if self._safe_fs_active():
                bound_filesystem = self._restricted_fs_proxy()._module
                normalized_name = name[3:] if name.startswith("fs_") else name
                for candidate in (name, normalized_name, f"fs_{normalized_name}"):
                    if hasattr(bound_filesystem, candidate):
                        operation = getattr(self._restricted_fs_proxy(), candidate)
                        return operation(*args, **kwargs)
                return self._deny_unbound_fs_attribute(normalized_name)
            return function(*args, **kwargs)

        invoke.__name__ = getattr(function, "__name__", name)
        _LEGACY_FS_CALLABLES.add(invoke)
        return invoke

    def __repr__(self) -> str:
        return f"<module '{self._module_name}'>"

    def _load_native(self, module_name: str):
        special = _SPECIAL_NATIVE_MODULES.get(module_name)
        candidates = [
            f"sona.stdlib.{special}" if special else "",
            f"sona.stdlib.native_{module_name}",
            f"sona.stdlib.{module_name}",
        ]
        last_error = None
        for candidate in candidates:
            if not candidate:
                continue
            try:
                return importlib.import_module(candidate)
            except Exception as exc:
                last_error = exc
        raise ImportError(
            f"Could not load native layer for {module_name}: {last_error}"
        )

    def __getattr__(self, name: str):
        if name.startswith("_"):
            raise AttributeError(name)
        if name == self._module_name:
            if self._safe_fs_active():
                return self._restricted_fs_proxy()
            if self._module_name == "fs":
                # Keep the module-like surface dynamic. Returning the raw
                # module proxy would let callers retain a native callable (or
                # imported module object) across a later Safe Mode transition.
                return self
            return self._proxy
        if self._safe_fs_active():
            bound_filesystem = self._restricted_fs_proxy()._module
            if hasattr(bound_filesystem, name):
                return getattr(bound_filesystem, name)
            prefixed = f"fs_{name}"
            if hasattr(bound_filesystem, prefixed):
                return getattr(bound_filesystem, prefixed)
            return self._deny_unbound_fs_attribute(name)
        if hasattr(self._native, name):
            native_name = name
        else:
            native_name = ""
        prefixed = f"{self._module_name}_{name}"
        if not native_name and hasattr(self._native, prefixed):
            native_name = prefixed
        if not native_name:
            raise AttributeError(name)

        value = getattr(self._native, native_name)
        if self._module_name == "fs":
            exported = getattr(self._native, "__all__", ())
            if native_name not in exported or not callable(value):
                raise AttributeError(name)
            return self._guard_legacy_fs_callable(name, value)
        return value
