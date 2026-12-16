"""Azure OpenAI setup helper for the Sona CLI."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from sona.localization import message
from sona.stdlib._process_capture import capture_bounded_output
from sona._process_tree import popen_managed_process_tree

DEFAULT_DEPLOYMENT = "gpt-4o-mini"
DEFAULT_LOCAL_MODEL = "qwen2.5-coder:7b"
ENV_KEYS = (
    "AZURE_OPENAI_ENDPOINT",
    "AZURE_OPENAI_API_KEY",
    "AZURE_OPENAI_DEPLOYMENT",
    "AZURE_OPENAI_DEPLOYMENT_NAME",
    "SONA_AI_PROVIDER",
    "SONA_AI_MAX_TOKENS",
    "SONA_AI_TEMPERATURE",
)
LOCAL_ENV_KEYS = (
    "SONA_AI_PROVIDER",
    "SONA_AI_BACKEND",
    "SONA_OLLAMA_MODEL",
    "OLLAMA_HOST",
    "SONA_AI_MAX_TOKENS",
    "SONA_AI_TEMPERATURE",
)
LOCAL_QWEN_MODEL_PREFERENCE = (
    "qwen3-coder-next",
    "qwen3-coder:30b",
    "qwen3-coder:480b",
    "qwen2.5-coder:7b",
    "qwen2.5-coder:14b",
    "qwen2.5-coder:32b",
    "qwen2.5-coder:3b",
    "qwen2.5-coder:1.5b",
    "qwen2.5-coder:0.5b",
    "qwen3:32b",
    "qwen3:14b",
    "qwen3:8b",
    "qwen2.5:14b",
    "qwen2.5:7b",
    "qwen2.5:3b",
)


class UnsafeSetupPathError(OSError):
    """Raised when a setup output path aliases another filesystem object."""


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    process, job = popen_managed_process_tree(
        cmd,
        shell=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        kill_on_close=False,
    )
    try:
        captured = capture_bounded_output(process, timeout=None, process_job=job)
    finally:
        if job is not None:
            job.close()
    return subprocess.CompletedProcess(cmd, captured.returncode, captured.stdout, captured.stderr)


def _az_json(args: list[str]) -> Any:
    cp = _run(["az", *args, "-o", "json"])
    if cp.returncode != 0:
        detail = cp.stderr.strip() or cp.stdout.strip() or "Azure CLI call failed"
        raise RuntimeError(
            message("setup.azure.cliFailure", "Azure CLI call failed: {detail}", detail=detail)
        )
    try:
        return json.loads(cp.stdout or "null")
    except Exception as exc:
        raise RuntimeError(
            message(
                "setup.azure.parseFailure",
                "Failed to parse Azure CLI JSON: {detail}",
                detail=exc,
            )
        ) from exc


def _sona_home() -> Path:
    override = os.getenv("SONA_HOME")
    if override:
        return Path(override).expanduser()
    return Path.home() / ".sona"


def _ensure_az_login() -> None:
    cp = _run(["az", "account", "show", "-o", "none"])
    if cp.returncode == 0:
        return

    print(message("setup.azure.loginStarting", "[INFO] Launching Azure login."))
    login = _run(["az", "login", "-o", "none"])
    if login.returncode != 0:
        raise RuntimeError(
            message(
                "setup.azure.loginFailed",
                "Azure login failed. Run 'az login' and retry.",
            )
        )


def _list_openai_accounts() -> list[dict[str, Any]]:
    accounts = _az_json(["cognitiveservices", "account", "list", "--kind", "OpenAI"])
    items: list[dict[str, Any]] = []
    for account in accounts or []:
        properties = account.get("properties") or {}
        items.append(
            {
                "name": account.get("name"),
                "rg": account.get("resourceGroup"),
                "location": account.get("location"),
                "endpoint": properties.get("endpoint"),
            }
        )
    return items


def _choose(items: list[dict[str, Any]], label: str) -> dict[str, Any]:
    if not items:
        raise RuntimeError(
            message(
                "setup.azure.noAccount",
                "No {label} found in your Azure account.",
                label=label,
            )
        )
    if len(items) == 1:
        return items[0]

    print(
        "\n"
        + message("setup.azure.selectAccount", "Select a {label}:", label=label)
    )
    for index, item in enumerate(items, 1):
        print(
            f"  {index}. {item.get('name')} "
            f"(rg={item.get('rg')}, location={item.get('location')})"
        )

    while True:
        choice = input(
            message(
                "setup.azure.chooseNumber",
                "Enter 1-{count}: ",
                count=len(items),
            )
        ).strip()
        if choice.isdigit() and 1 <= int(choice) <= len(items):
            return items[int(choice) - 1]
        print(message("setup.azure.invalidSelection", "Invalid selection. Try again."))


def _get_keys(name: str, resource_group: str) -> dict[str, str]:
    keys = _az_json(
        [
            "cognitiveservices",
            "account",
            "keys",
            "list",
            "-n",
            name,
            "-g",
            resource_group,
        ]
    )
    if not keys or not keys.get("key1"):
        raise RuntimeError(
            message(
                "setup.azure.keysFailed",
                "Failed to retrieve keys for the selected account.",
            )
        )
    return keys


def _normalize_deployment(name: str) -> str:
    candidate = name.strip()
    return candidate or DEFAULT_DEPLOYMENT


def _validate_standalone_file(path: Path, label: str) -> None:
    is_junction = getattr(path, "is_junction", None)
    if path.is_symlink() or (callable(is_junction) and is_junction()):
        raise UnsafeSetupPathError(f"{label} is a symbolic link or junction")
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if not stat.S_ISREG(info.st_mode) or info.st_nlink > 1:
        raise UnsafeSetupPathError(f"{label} is not a standalone regular file")


def _atomic_write_text(path: Path, content: str, parent: Path) -> None:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".sona-setup-",
        dir=parent,
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            descriptor = -1
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass


def _write_user_config(endpoint: str, api_key: str, deployment: str) -> Path:
    config_dir = _sona_home()
    config_dir.mkdir(parents=True, exist_ok=True)
    config_path = config_dir / "config.json"
    _validate_standalone_file(config_path, "user config")
    payload = {
        "endpoint": endpoint,
        "credential_env": "AZURE_OPENAI_API_KEY",
        "deployment": deployment,
    }
    _atomic_write_text(config_path, json.dumps(payload, indent=2) + "\n", config_dir)
    return config_path


def _write_local_config(model: str, host: str) -> Path:
    config_dir = _sona_home()
    config_dir.mkdir(parents=True, exist_ok=True)
    config_path = config_dir / "config.json"
    _validate_standalone_file(config_path, "user config")
    payload = {
        "provider": "ollama",
        "backend": "ollama",
        "model": model,
        "ollama_host": host,
    }
    _atomic_write_text(config_path, json.dumps(payload, indent=2) + "\n", config_dir)
    return config_path


def _format_env_value(value: str) -> str:
    if value == "" or any(character.isspace() for character in value) or "#" in value:
        return json.dumps(value)
    return value


def _parse_env_key(line: str) -> str | None:
    stripped = line.strip()
    if not stripped or stripped.startswith("#") or "=" not in stripped:
        return None
    key, _value = stripped.split("=", 1)
    key = key.strip()
    return key or None


def _validate_env_path(env_path: Path) -> None:
    _validate_standalone_file(env_path, "workspace .env")


def _atomic_write_env(env_path: Path, content: str, workspace_path: Path) -> None:
    _atomic_write_text(env_path, content, workspace_path)


def _update_env_values(
    workspace_dir: str | os.PathLike[str],
    updates: dict[str, str],
    ordered_keys: tuple[str, ...],
    *,
    header: str = "# Local environment for Sona. Do not commit secrets.",
) -> Path:
    workspace_path = Path(workspace_dir)
    workspace_path.mkdir(parents=True, exist_ok=True)
    env_path = workspace_path / ".env"
    _validate_env_path(env_path)

    if env_path.exists():
        lines = env_path.read_text(encoding="utf-8", errors="replace").splitlines()
    else:
        lines = []

    seen: set[str] = set()
    rewritten: list[str] = []
    for line in lines:
        key = _parse_env_key(line)
        if key in updates:
            rewritten.append(f"{key}={_format_env_value(str(updates[key]))}")
            seen.add(key)
        else:
            rewritten.append(line)

    if rewritten and rewritten[-1].strip():
        rewritten.append("")

    missing_keys = [key for key in ordered_keys if key in updates and key not in seen]
    if missing_keys and not rewritten:
        rewritten.append(header)
    elif missing_keys and rewritten[-1].strip():
        rewritten.append("")

    for key in missing_keys:
        rewritten.append(f"{key}={_format_env_value(str(updates[key]))}")

    _atomic_write_env(
        env_path,
        "\n".join(rewritten).rstrip() + "\n",
        workspace_path,
    )
    return env_path


def _update_env_file(
    workspace_dir: str | os.PathLike[str],
    endpoint: str,
    api_key: str,
    deployment: str,
) -> Path:
    env_path = Path(workspace_dir) / ".env"
    _validate_env_path(env_path)
    lines = (
        env_path.read_text(encoding="utf-8", errors="replace").splitlines()
        if env_path.exists()
        else []
    )
    existing: dict[str, str] = {}
    for line in lines:
        key = _parse_env_key(line)
        if key and "=" in line:
            _raw_key, raw_value = line.split("=", 1)
            existing[key] = raw_value.strip()

    updates = {
        "AZURE_OPENAI_ENDPOINT": endpoint,
        "AZURE_OPENAI_API_KEY": api_key,
        "AZURE_OPENAI_DEPLOYMENT": deployment,
        "AZURE_OPENAI_DEPLOYMENT_NAME": deployment,
        "SONA_AI_PROVIDER": existing.get("SONA_AI_PROVIDER", "azure"),
        "SONA_AI_MAX_TOKENS": existing.get("SONA_AI_MAX_TOKENS", "150"),
        "SONA_AI_TEMPERATURE": existing.get("SONA_AI_TEMPERATURE", "0.3"),
    }

    return _update_env_values(workspace_dir, updates, ENV_KEYS)


def _update_local_env_file(
    workspace_dir: str | os.PathLike[str],
    model: str,
    host: str,
) -> Path:
    updates = {
        "SONA_AI_PROVIDER": "ollama",
        "SONA_AI_BACKEND": "ollama",
        "SONA_OLLAMA_MODEL": model,
        "OLLAMA_HOST": host,
        "SONA_AI_MAX_TOKENS": "150",
        "SONA_AI_TEMPERATURE": "0.3",
    }
    return _update_env_values(workspace_dir, updates, LOCAL_ENV_KEYS)


def _local_model_status(model: str | None = None) -> dict[str, Any]:
    from .ai.local_models import ensure_local_model

    return ensure_local_model(
        model or DEFAULT_LOCAL_MODEL,
        quiet=True,
        timeout=0.75,
    )


def _select_installed_qwen_model(models: list[str]) -> str | None:
    if not models:
        return None
    by_lower = {model.lower(): model for model in models}
    for candidate in LOCAL_QWEN_MODEL_PREFERENCE:
        matched = by_lower.get(candidate.lower())
        if matched:
            return matched
    for model in models:
        lowered = model.lower()
        if "qwen" in lowered and "coder" in lowered:
            return model
    for model in models:
        lowered = model.lower()
        if "qwen" in lowered and "vl" not in lowered:
            return model
    for model in models:
        if "qwen" in model.lower():
            return model
    return None


def _manual_provider_choice(value: str) -> str | None:
    lowered = value.strip().lower()
    if lowered in {"azure", "az", "openai", "azure-openai", "azure_openai"}:
        return "azure"
    if lowered in {
        "local",
        "ollama",
        "offline",
        "qwen",
        "qwen2.5",
        "qwen2.5-coder",
        "qwen3",
        "qwen3-coder",
    }:
        return "local"
    return None


def _looks_like_local_model(value: str) -> bool:
    lowered = value.strip().lower()
    return "qwen" in lowered and ("coder" in lowered or ":" in lowered)


def _input(prompt: str) -> str | None:
    try:
        return input(prompt)
    except EOFError:
        return None


def _manual_azure_setup(
    dry_run: bool,
    workspace_dir: str | os.PathLike[str] | None,
    *,
    endpoint: str | None = None,
    write_env_secret: bool = False,
) -> int:
    print(message("setup.azure.manualTitle", "[INFO] Manual Azure OpenAI setup"))
    print(
        message(
            "setup.azure.manualIntro",
            "You'll need your Azure OpenAI endpoint, API key, and deployment name.",
        )
    )

    endpoint = (
        endpoint
        or (
            _input(
                message("setup.azure.endpointPrompt", "Azure OpenAI endpoint: ")
            )
            or ""
        )
    ).strip()
    if not endpoint:
        print(message("setup.azure.endpointRequired", "[ERROR] Endpoint is required."))
        return 1

    api_key = (_input(message("setup.azure.apiKeyPrompt", "API key: ")) or "").strip()
    if not api_key:
        print(message("setup.azure.apiKeyRequired", "[ERROR] API key is required."))
        return 1

    raw_deployment = (
        _input(
            message(
                "setup.azure.deploymentPrompt",
                "Deployment name [{deployment}]: ",
                deployment=DEFAULT_DEPLOYMENT,
            )
        )
        or ""
    ).strip()
    deployment = _normalize_deployment(raw_deployment or DEFAULT_DEPLOYMENT)

    print("\n" + message("setup.plannedConfiguration", "Planned configuration:"))
    print(message("setup.azure.endpointLabel", "  Endpoint:   {endpoint}", endpoint=endpoint))
    print(
        message(
            "setup.azure.deploymentLabel",
            "  Deployment: {deployment}",
            deployment=deployment,
        )
    )

    if dry_run:
        print(message("setup.dryRun", "[INFO] Dry run: skipping writes."))
        return 0

    try:
        config_path = _write_user_config(endpoint, api_key, deployment)
    except UnsafeSetupPathError:
        print(
            message(
                "setup.configUnsafe",
                "[ERROR] Refusing to replace a linked or non-regular user config file.",
            )
        )
        return 8
    print(
        message("setup.configWritten", "[OK] Wrote user config: {path}", path=config_path)
    )

    if write_env_secret:
        try:
            env_path = _update_env_file(
                workspace_dir or os.getcwd(), endpoint, api_key, deployment
            )
        except UnsafeSetupPathError:
            print(
                message(
                    "setup.envUnsafe",
                    "[ERROR] Refusing to update a linked or non-regular workspace .env file.",
                )
            )
            return 8
        print(message("setup.envUpdated", "[OK] Updated workspace .env: {path}", path=env_path))
    else:
        print(
            message(
                "setup.azure.keyNotPersisted",
                "[INFO] API key was not persisted. Use the process environment or rerun "
                "with --write-env-secret.",
            )
        )
    print(message("setup.azure.manualComplete", "[OK] Manual Azure setup complete."))
    return 0


def _manual_local_setup(
    dry_run: bool,
    workspace_dir: str | os.PathLike[str] | None,
    *,
    initial_model: str | None = None,
) -> int:
    from .ai.local_models import sanitize_ollama_error, sanitize_ollama_host

    print(message("setup.local.manualTitle", "[INFO] Manual local AI setup"))
    print(
        message(
            "setup.local.manualIntro",
            "This uses an Ollama model that is already downloaded.",
        )
    )

    initial_status = _local_model_status(DEFAULT_LOCAL_MODEL)
    installed_models = list(initial_status.get("models") or [])
    detected_model = _select_installed_qwen_model(installed_models)
    default_model = detected_model or DEFAULT_LOCAL_MODEL

    if initial_model:
        model = initial_model.strip() or default_model
    else:
        raw_model = (
            _input(
                message(
                    "setup.local.modelPrompt",
                    "Ollama model [{model}]: ",
                    model=default_model,
                )
            )
            or ""
        ).strip()
        model = raw_model or default_model

    status = (
        initial_status
        if model == initial_status.get("model")
        else _local_model_status(model)
    )
    host = str(status.get("ollama_host") or "http://localhost:11434")
    display_host = sanitize_ollama_host(host)

    if not status.get("ollama_running"):
        print(
            message(
                "setup.local.ollamaUnavailable",
                "[ERROR] Ollama is not running or is not reachable.",
            )
        )
        if status.get("error"):
            print(
                message(
                    "setup.local.runtimeDetail",
                    "        Runtime detail: {detail}",
                    detail=sanitize_ollama_error(status["error"]),
                )
            )
        print(
            message(
                "setup.local.startOllama",
                "        Start Ollama, then rerun: sona setup manual",
            )
        )
        return 1

    if not status.get("installed"):
        print(
            message(
                "setup.local.modelMissing",
                "[ERROR] Model '{model}' is not installed in Ollama.",
                model=model,
            )
        )
        print(
            message(
                "setup.local.modelPullSona",
                "        Download it with: sona ai-model pull --model {model}",
                model=model,
            )
        )
        print(
            message(
                "setup.local.modelPullOllama",
                "        Or run: ollama pull {model}",
                model=model,
            )
        )
        return 1

    print("\n" + message("setup.plannedConfiguration", "Planned configuration:"))
    print(message("setup.local.providerLabel", "  Provider:   Ollama"))
    print(message("setup.local.hostLabel", "  Host:       {host}", host=display_host))
    print(message("setup.local.modelLabel", "  Model:      {model}", model=model))

    if dry_run:
        print(message("setup.dryRun", "[INFO] Dry run: skipping writes."))
        return 0

    config_path = _write_local_config(model, host)
    print(message("setup.configWritten", "[OK] Wrote user config: {path}", path=config_path))

    env_path = _update_local_env_file(workspace_dir or os.getcwd(), model, host)
    print(message("setup.envUpdated", "[OK] Updated workspace .env: {path}", path=env_path))
    print(message("setup.local.manualComplete", "[OK] Manual local AI setup complete."))
    return 0


def _manual_setup(
    dry_run: bool,
    workspace_dir: str | os.PathLike[str] | None,
    write_env_secret: bool = False,
) -> int:
    print(message("setup.manualTitle", "[INFO] Manual Sona AI setup"))
    first_raw = _input(
        message("setup.providerPrompt", "Provider [azure/local] (Enter for azure): ")
    )
    if first_raw is None:
        print(message("setup.azure.endpointRequired", "[ERROR] Endpoint is required."))
        return 1

    first = first_raw.strip()
    if not first:
        return _manual_azure_setup(
            dry_run, workspace_dir, write_env_secret=write_env_secret
        )

    choice = _manual_provider_choice(first)
    if choice == "local":
        return _manual_local_setup(dry_run, workspace_dir)
    if choice == "azure":
        return _manual_azure_setup(
            dry_run, workspace_dir, write_env_secret=write_env_secret
        )
    if _looks_like_local_model(first):
        return _manual_local_setup(dry_run, workspace_dir, initial_model=first)

    # Backward compatibility: older integrations send the Azure endpoint first.
    return _manual_azure_setup(
        dry_run, workspace_dir, endpoint=first, write_env_secret=write_env_secret
    )


def setup_azure(
    dry_run: bool = False,
    workspace_dir: str | os.PathLike[str] | None = None,
    manual_mode: bool = False,
    write_env_secret: bool = False,
) -> int:
    """Run interactive Azure OpenAI setup and return a process-style exit code."""
    if manual_mode:
        return _manual_setup(dry_run, workspace_dir, write_env_secret=write_env_secret)

    try:
        version = _run(["az", "version", "-o", "none"])
    except FileNotFoundError:
        print(
            message(
                "setup.azure.cliMissing",
                "[ERROR] Azure CLI not found. Install it from https://aka.ms/azcli.",
            )
        )
        print(message("setup.azure.useManual", "        Or use: sona setup manual"))
        return 2

    if version.returncode != 0:
        print(
            message(
                "setup.azure.cliNotWorking",
                "[ERROR] Azure CLI not found or not working.",
            )
        )
        print(
            message(
                "setup.azure.installOrManual",
                "        Install it from https://aka.ms/azcli or use: sona setup manual",
            )
        )
        return 2

    try:
        _ensure_az_login()
    except Exception:
        print(
            message(
                "setup.azure.failureDetailsWithheld",
                "[ERROR] Azure setup failed safely; exception details withheld.",
            )
        )
        return 3

    try:
        choice = _choose(
            _list_openai_accounts(),
            message("setup.azure.accountLabel", "Azure OpenAI account"),
        )
    except Exception:
        print(
            message(
                "setup.azure.failureDetailsWithheld",
                "[ERROR] Azure setup failed safely; exception details withheld.",
            )
        )
        return 4

    name = choice.get("name")
    resource_group = choice.get("rg")
    endpoint = choice.get("endpoint") or ""
    if not name or not resource_group:
        print(
            message(
                "setup.azure.accountIncomplete",
                "[ERROR] Selected account is missing a name or resource group.",
            )
        )
        return 5
    if not endpoint:
        print(
            message(
                "setup.azure.endpointMissing",
                "[ERROR] Selected account has no visible endpoint.",
            )
        )
        return 5

    try:
        keys = _get_keys(name, resource_group)
    except Exception:
        print(
            message(
                "setup.azure.failureDetailsWithheld",
                "[ERROR] Azure setup failed safely; exception details withheld.",
            )
        )
        return 6

    api_key = keys.get("key1") or keys.get("key2") or ""
    if not api_key:
        print(message("setup.azure.apiKeyMissing", "[ERROR] Failed to get an API key."))
        return 7

    raw_deployment = (
        _input(
            message(
                "setup.azure.deploymentPrompt",
                "Deployment name [{deployment}]: ",
                deployment=DEFAULT_DEPLOYMENT,
            )
        )
        or ""
    ).strip()
    deployment = _normalize_deployment(raw_deployment or DEFAULT_DEPLOYMENT)

    print("\n" + message("setup.plannedConfiguration", "Planned configuration:"))
    print(message("setup.azure.endpointLabel", "  Endpoint:   {endpoint}", endpoint=endpoint))
    print(
        message(
            "setup.azure.deploymentLabel",
            "  Deployment: {deployment}",
            deployment=deployment,
        )
    )

    if dry_run:
        print(message("setup.dryRun", "[INFO] Dry run: skipping writes."))
        return 0

    try:
        config_path = _write_user_config(endpoint, api_key, deployment)
    except UnsafeSetupPathError:
        print(
            message(
                "setup.configUnsafe",
                "[ERROR] Refusing to replace a linked or non-regular user config file.",
            )
        )
        return 8
    print(
        message("setup.configWritten", "[OK] Wrote user config: {path}", path=config_path)
    )

    if write_env_secret:
        try:
            env_path = _update_env_file(
                workspace_dir or os.getcwd(), endpoint, api_key, deployment
            )
        except UnsafeSetupPathError:
            print(
                message(
                    "setup.envUnsafe",
                    "[ERROR] Refusing to update a linked or non-regular workspace .env file.",
                )
            )
            return 8
        print(message("setup.envUpdated", "[OK] Updated workspace .env: {path}", path=env_path))
    else:
        print(
            message(
                "setup.azure.keyNotPersisted",
                "[INFO] API key was not persisted. Use the process environment or rerun "
                "with --write-env-secret.",
            )
        )
    print(message("setup.azure.complete", "[OK] Azure setup complete."))
    return 0


if __name__ == "__main__":
    raise SystemExit(setup_azure())
