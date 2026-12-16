"""Preview-first developer task orchestration."""
from __future__ import annotations

import errno
import hashlib
import math
import os
import re
import stat
import time
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from typing import Callable

from sona.localization import message

from .config import resolve_config, resolve_credential
from .contracts import (
    BudgetEstimate,
    ExecutionReceipt,
    TaskPlan,
    TaskRequest,
    TaskResult,
    TaskStatus,
    maximum_output_tokens_for,
)
from .diagnostics import diagnostic
from .governance import append_audit, load_policy, policy_hash
from .models import ModelRegistry
from .providers import (
    DeterministicProvider,
    HuggingFaceEndpointProvider,
    HuggingFaceLocalProvider,
    JsonHttpProvider,
    OllamaProvider,
)
from .receipts import build_task_receipt, write_receipt, write_receipt_at
from .routing import route


def _read_workspace_source(path: Path, workspace: Path, maximum_bytes: int) -> bytes | None:
    """Read a bounded regular file only while its opened identity stays in-root."""
    try:
        before = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(before.st_mode) or not before.st_ino:
        raise OSError("workspace source changed during access")

    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_CLOEXEC", 0)
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(path, flags)
    except FileNotFoundError:
        return None
    except OSError as exc:
        if exc.errno in {errno.ELOOP, errno.EMLINK, errno.ENOTDIR}:
            raise OSError("workspace source changed during access") from None
        raise

    try:
        opened = os.fstat(descriptor)
        if (
            not stat.S_ISREG(opened.st_mode)
            or not opened.st_ino
            or (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino)
        ):
            raise OSError("workspace source changed during access")
        try:
            final_path = path.resolve(strict=True)
            final_path.relative_to(workspace)
            current = path.stat()
        except (OSError, ValueError):
            raise OSError("workspace source changed during access") from None
        if (current.st_dev, current.st_ino) != (opened.st_dev, opened.st_ino):
            raise OSError("workspace source changed during access")

        with os.fdopen(descriptor, "rb") as stream:
            descriptor = -1
            return stream.read(maximum_bytes + 1)
    finally:
        if descriptor >= 0:
            os.close(descriptor)


_SAFE_TASK_RECEIPT_ID = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]{0,126}[A-Za-z0-9])?\Z")
_WINDOWS_RESERVED_RECEIPT_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{number}" for number in range(1, 10)),
    *(f"LPT{number}" for number in range(1, 10)),
}


def _task_receipt_filename(task_id: str) -> str:
    """Keep conventional IDs readable; map unsafe IDs to a path-safe stable name."""
    if (
        _SAFE_TASK_RECEIPT_ID.fullmatch(task_id)
        and task_id.split(".", 1)[0].upper() not in _WINDOWS_RESERVED_RECEIPT_NAMES
    ):
        return f"{task_id}.json"
    digest = hashlib.sha256(task_id.encode("utf-8", errors="surrogatepass")).hexdigest()
    return f"sha256-{digest}.json"


@contextmanager
def _guard_task_receipt_directory(workspace: Path):
    """Keep receipt writes anchored beneath the workspace while they are written."""
    root = workspace.resolve(strict=True)
    current = root
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class _ByHandleFileInformation(ctypes.Structure):
            _fields_ = [
                ("attributes", wintypes.DWORD),
                ("creation_time_low", wintypes.DWORD),
                ("creation_time_high", wintypes.DWORD),
                ("access_time_low", wintypes.DWORD),
                ("access_time_high", wintypes.DWORD),
                ("write_time_low", wintypes.DWORD),
                ("write_time_high", wintypes.DWORD),
                ("volume_serial", wintypes.DWORD),
                ("size_high", wintypes.DWORD),
                ("size_low", wintypes.DWORD),
                ("link_count", wintypes.DWORD),
                ("file_index_high", wintypes.DWORD),
                ("file_index_low", wintypes.DWORD),
            ]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        create_file = kernel32.CreateFileW
        create_file.argtypes = (
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.LPVOID,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.HANDLE,
        )
        create_file.restype = wintypes.HANDLE
        get_info = kernel32.GetFileInformationByHandle
        get_info.argtypes = (wintypes.HANDLE, ctypes.POINTER(_ByHandleFileInformation))
        get_info.restype = wintypes.BOOL
        close_handle = kernel32.CloseHandle
        close_handle.argtypes = (wintypes.HANDLE,)
        close_handle.restype = wintypes.BOOL

        handles = []
        invalid_handle = ctypes.c_void_p(-1).value
        directory_attribute = 0x10
        reparse_attribute = 0x400
        backup_semantics = 0x02000000
        open_reparse_point = 0x00200000
        try:
            for component in (None, ".sona", "receipts", "tasks"):
                if component is not None:
                    candidate = current / component
                    try:
                        candidate.mkdir()
                    except FileExistsError:
                        pass
                    current = candidate
                handle = create_file(
                    str(current),
                    0x80,  # FILE_READ_ATTRIBUTES
                    0x1 | 0x2,  # Request read/write sharing; identity checks verify the path.
                    None,
                    3,  # OPEN_EXISTING
                    backup_semantics | open_reparse_point,
                    None,
                )
                if handle == invalid_handle:
                    raise ctypes.WinError(ctypes.get_last_error())
                handles.append(handle)
                details = _ByHandleFileInformation()
                if not get_info(handle, ctypes.byref(details)):
                    raise ctypes.WinError(ctypes.get_last_error())
                if not details.attributes & directory_attribute or details.attributes & reparse_attribute:
                    raise OSError("Task receipt directory is not a regular in-workspace directory.")
            final = handles[-1]
            details = _ByHandleFileInformation()
            if not get_info(final, ctypes.byref(details)):
                raise ctypes.WinError(ctypes.get_last_error())
            identity_stat = os.stat(current)
            handle_index = (details.file_index_high << 32) | details.file_index_low
            if handle_index != identity_stat.st_ino:
                raise OSError("Task receipt directory changed during validation.")
            identity = identity_stat.st_dev, identity_stat.st_ino
            yield current, None, identity
        finally:
            for handle in reversed(handles):
                close_handle(handle)
        return

    if not hasattr(os, "O_DIRECTORY") or not hasattr(os, "O_NOFOLLOW"):
        raise OSError("Safe task receipt directory handles are unavailable on this platform.")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
    descriptors = [os.open(root, flags)]
    current_fd = descriptors[0]
    try:
        for component in (".sona", "receipts", "tasks"):
            try:
                os.mkdir(component, dir_fd=current_fd)
            except FileExistsError:
                pass
            current_fd = os.open(component, flags, dir_fd=current_fd)
            descriptors.append(current_fd)
            if not stat.S_ISDIR(os.fstat(current_fd).st_mode):
                raise OSError("Task receipt directory is not a regular in-workspace directory.")
        identity = os.fstat(current_fd)
        yield root.joinpath(".sona", "receipts", "tasks"), current_fd, (
            identity.st_dev,
            identity.st_ino,
        )
    finally:
        for descriptor in reversed(descriptors):
            os.close(descriptor)


class DeveloperIntelligenceService:
    def __init__(
        self, workspace: str | Path, registry: ModelRegistry | None = None,
        credential_resolver: Callable[[str], str | None] | None = None,
    ):
        self.workspace = Path(workspace).resolve()
        self.config = resolve_config(self.workspace)
        self.policy, self.policy_source = load_policy(self.workspace)
        self.registry = registry or ModelRegistry()
        self.credential_resolver = credential_resolver
        self._configure_builtin_models()
        self.registry.load_directory(Path(os.getenv("SONA_HOME", Path.home() / ".sona")) / "models", override=True)
        self.registry.load_directory(self.workspace / ".sona" / "models", override=True)

    def _configure_builtin_models(self) -> None:
        providers = self.config.get("providers", {})
        ollama = self.registry.get("ollama:qwen2.5-coder:7b")
        if ollama:
            model_name = str(providers.get("ollama_model") or ollama.provider_model_name)
            self.registry.upsert(replace(
                ollama, model_id=f"ollama:{model_name}", provider_model_name=model_name,
                configuration={"host": providers.get("ollama_host") or "http://127.0.0.1:11434"},
            ))

        azure = self.registry.get("azure:configured-deployment")
        endpoint = providers.get("azure_endpoint")
        deployment = providers.get("azure_deployment")
        if azure and endpoint and deployment:
            url = str(endpoint).rstrip("/") + f"/openai/deployments/{deployment}/chat/completions?api-version=2024-02-15-preview"
            self.registry.upsert(replace(azure, enabled=True, provider_model_name=str(deployment), configuration={"endpoint": url, "credential_env": "AZURE_OPENAI_API_KEY"}))
        compatible = self.registry.get("openai-compatible:configured-model")
        compatible_endpoint = providers.get("openai_compatible_endpoint")
        compatible_model = providers.get("openai_compatible_model")
        if compatible and compatible_endpoint and compatible_model:
            self.registry.upsert(replace(
                compatible, enabled=True, provider_model_name=str(compatible_model),
                configuration={"endpoint": str(compatible_endpoint), "credential_env": "SONA_OPENAI_COMPATIBLE_API_KEY"},
            ))

    def _credential(self, environment_name: str) -> str | None:
        if self.credential_resolver is not None:
            injected = self.credential_resolver(environment_name)
            if injected:
                return injected
        return resolve_credential(self.workspace, environment_name)

    def execute(self, request: TaskRequest, *, write_task_receipt: bool = True) -> TaskResult:
        started = time.perf_counter()
        if not request.instruction.strip():
            result = TaskResult(request.task_id, request.task_type, TaskStatus.FAILED, "Task instruction is required.", diagnostics=(diagnostic("SONA-AI-006", "provider", "Task instruction is required."),))
            return self._receipt(request, result, started) if write_task_receipt else result
        limits = self.policy.get("limits", {})
        max_files = min(request.constraints.maximum_files, int(limits.get("maximum_files_per_task", 10)))
        if len(request.target_files) > max_files:
            result = TaskResult(request.task_id, request.task_type, TaskStatus.DENIED, "Task exceeds the file-count limit.", diagnostics=(diagnostic("SONA-GOV-004", "governance", f"Maximum files per task is {max_files}."),))
            return self._receipt(request, result, started) if write_task_receipt else result
        max_context = min(request.constraints.maximum_context_tokens, int(limits.get("maximum_context_tokens", 32000)))
        estimated_context = math.ceil((len(request.instruction) + len(request.context.selected_text or "")) / 4)
        if estimated_context > max_context:
            result = TaskResult(request.task_id, request.task_type, TaskStatus.DENIED, "Task exceeds the context limit.", diagnostics=(diagnostic("SONA-GOV-004", "governance", f"Maximum context is {max_context} estimated tokens."),))
            return self._receipt(request, result, started) if write_task_receipt else result
        routed = route(request, self.registry, self.config, self.policy, self.policy_source)
        for decision in routed.governance:
            append_audit(self.workspace, decision)
        if routed.model is None:
            approval = any(item.get("decision") == "require_approval" for item in routed.governance)
            status = TaskStatus.APPROVAL_REQUIRED if approval else TaskStatus.UNAVAILABLE
            diagnostic_id = "SONA-GOV-003" if approval else "SONA-AI-002"
            category = "governance" if approval else "provider"
            result = TaskResult(request.task_id, request.task_type, status, "; ".join(routed.explanation), diagnostics=(diagnostic(diagnostic_id, category, "Provider use requires approval." if approval else "No compatible model is available.", hint="Inspect `sona model list` and the governance policy."),), governance_decisions=routed.governance)
            return self._receipt(request, result, started) if write_task_receipt else result
        model = routed.model
        input_tokens = math.ceil((len(request.instruction) + len(request.context.selected_text or "")) / 4)
        maximum_output_tokens = maximum_output_tokens_for(request.task_type)
        estimated_cost = None
        if model.input_cost_per_million_usd is not None and model.output_cost_per_million_usd is not None:
            estimated_cost = (
                input_tokens * model.input_cost_per_million_usd / 1_000_000
                + maximum_output_tokens * model.output_cost_per_million_usd / 1_000_000
            )
        estimate = BudgetEstimate(estimated_input_tokens=input_tokens, maximum_output_tokens=maximum_output_tokens, estimated_cost_usd=estimated_cost, method="characters_per_token_v1")
        try:
            if model.provider_id == "deterministic":
                response = DeterministicProvider().execute(request, model)
            elif model.provider_id == "ollama":
                response = OllamaProvider().execute(request, model)
            elif model.provider_id == "huggingface" and model.locality == "local":
                response = HuggingFaceLocalProvider().execute(request, model)
            elif model.provider_id == "huggingface":
                endpoint = str(model.configuration.get("endpoint") or "")
                if not endpoint:
                    raise RuntimeError("Hugging Face remote model has no configured endpoint")
                credential_env = str(model.configuration.get("credential_env") or "HF_TOKEN")
                response = HuggingFaceEndpointProvider(endpoint=endpoint, api_key=self._credential(credential_env)).execute(request, model)
            else:
                endpoint = str(model.configuration.get("endpoint") or "")
                if not endpoint:
                    raise RuntimeError(f"provider '{model.provider_id}' has no configured endpoint")
                credential_env = str(model.configuration.get("credential_env") or "")
                api_key = self._credential(credential_env) if credential_env else None
                response = JsonHttpProvider(endpoint=endpoint, api_key=api_key).execute(request, model)
            if (
                not isinstance(response, dict)
                or response.get("status", "ok") != "ok"
                or not isinstance(response.get("summary"), str)
                or not response["summary"].strip()
            ):
                raise RuntimeError("selected provider returned no usable result")
            proposed = request.task_type.value in {"edit", "fix", "refactor", "generate_tests"}
            deterministic_diagnostics = (
                self._deterministic_diagnostics(
                    request, maximum_context_tokens=max_context
                )
                if model.provider_id == "deterministic" else ()
            )
            context_exceeded = any(
                item.diagnostic_id == "SONA-GOV-004"
                for item in deterministic_diagnostics
            )
            source_failed = any(item.severity == "error" for item in deterministic_diagnostics)
            result = TaskResult(
                request.task_id, request.task_type,
                TaskStatus.DENIED if context_exceeded else (
                    TaskStatus.FAILED if source_failed
                    else (TaskStatus.PROPOSED if proposed else TaskStatus.OK)
                ),
                "Task exceeds the context limit." if context_exceeded else (
                    "Source validation failed." if source_failed
                    else str(response.get("summary") or "Task completed.")
                ),
                diagnostics=deterministic_diagnostics,
                plan=TaskPlan(summary=f"Preview {request.task_type.value} task.", intended_files=request.target_files, required_capabilities=("read_workspace",)),
                provider_id=model.provider_id, model_id=model.model_id,
                governance_decisions=routed.governance, budget=estimate,
            )
        except Exception:
            safe_error = message(
                "ai.providerFailure",
                "The selected AI provider request failed; check its configuration. "
                "Sensitive details are withheld.",
            )
            result = TaskResult(
                request.task_id,
                request.task_type,
                TaskStatus.FAILED,
                "Provider task failed.",
                diagnostics=(diagnostic(
                    "SONA-AI-003",
                    "provider",
                    safe_error,
                    hint="Verify optional dependencies and provider configuration.",
                ),),
                provider_id=model.provider_id,
                model_id=model.model_id,
                governance_decisions=routed.governance,
                budget=estimate,
                errors=("Provider task failed.",),
            )
        return self._receipt(request, result, started) if write_task_receipt else result

    def _deterministic_diagnostics(
        self, request: TaskRequest, *, maximum_context_tokens: int
    ):
        findings = []
        sources = []
        file_chars_used = 0
        profile = str(request.governance_metadata.get("profile") or "standard")
        for target in request.target_files:
            active_file = request.context.active_file
            if request.context.selected_text is not None and active_file and str(target) == str(active_file):
                sources.append((str(target), request.context.selected_text))
                continue
            path = Path(target)
            if not path.is_absolute():
                path = self.workspace / path
            try:
                resolved = path.resolve()
                resolved.relative_to(self.workspace)
            except (ValueError, OSError):
                continue
            if resolved.exists() and resolved.is_file():
                remaining_chars = (
                    maximum_context_tokens * 4
                    - len(request.instruction)
                    - len(request.context.selected_text or "")
                    - file_chars_used
                )
                maximum_bytes = max(0, remaining_chars) * 4 + 3
                contents = _read_workspace_source(
                    resolved, self.workspace, maximum_bytes
                )
                if contents is None:
                    continue
                source = contents.decode("utf-8-sig", errors="replace")
                if len(contents) > maximum_bytes or len(source) > remaining_chars:
                    return (
                        diagnostic(
                            "SONA-GOV-004",
                            "governance",
                            f"Maximum context is {maximum_context_tokens} estimated tokens.",
                        ),
                    )
                sources.append((str(resolved), source))
                file_chars_used += len(source)
        from .frontend import analyze_frontend
        for source_path, source in sources:
            findings.extend(analyze_frontend(source, file=source_path, profile=profile))
        return tuple(findings)

    def _receipt(self, request: TaskRequest, result: TaskResult, started: float) -> TaskResult:
        receipt = build_task_receipt(request, result, policy_hash=policy_hash(self.policy), duration_ms=int((time.perf_counter() - started) * 1000))
        filename = _task_receipt_filename(request.task_id)
        with _guard_task_receipt_directory(self.workspace) as (
            receipt_directory,
            directory_fd,
            directory_identity,
        ):
            path = receipt_directory / filename
            if directory_fd is None:
                write_receipt(
                    receipt,
                    path,
                    expected_parent_identity=directory_identity,
                )
            else:
                write_receipt_at(
                    receipt,
                    directory_fd,
                    filename,
                    expected_directory_path=receipt_directory,
                    expected_directory_identity=directory_identity,
                )
        execution_receipt = ExecutionReceipt(
            schema_version=1, task_id=request.task_id, receipt_hash=receipt.get("receipt_hash"),
            prompt_hash=receipt.get("prompt_hash"), response_hash=receipt.get("response_hash"),
            context_hash=receipt.get("context_hash"), policy_hash=receipt.get("policy_hash"),
            patch_hash=receipt.get("patch_hash"), started_at=receipt.get("started_at"),
            completed_at=receipt.get("completed_at"), duration_ms=int(receipt.get("duration_ms", 0)),
            status=result.status, provider_id=result.provider_id, model_id=result.model_id,
            metadata={"receipt_path": str(path)},
        )
        return TaskResult(
            task_id=result.task_id, task_type=result.task_type, status=result.status, summary=result.summary,
            diagnostics=result.diagnostics, plan=result.plan, patch_set=result.patch_set,
            provider_id=result.provider_id, model_id=result.model_id,
            governance_decisions=result.governance_decisions, budget=result.budget,
            approval=result.approval, verification_plan=result.verification_plan,
            verification=result.verification, execution_receipt=execution_receipt,
            receipt_path=str(path), errors=result.errors,
        )
