"""Lazy provider adapters. Network providers use bounded standard-library HTTP."""
from __future__ import annotations

import ipaddress
import json
import urllib.error
import urllib.request
from typing import Any, Protocol
from urllib.parse import urlsplit

from .contracts import TaskRequest, maximum_output_tokens_for
from .models import ModelDescriptor, existing_local_model_path

_CROSS_ORIGIN_REDIRECT_BLOCKED = "cross-origin provider redirect blocked"


class Provider(Protocol):
    def execute(self, request: TaskRequest, model: ModelDescriptor) -> dict[str, Any]: ...


def _http_origin(url: str) -> tuple[str, str, int] | None:
    try:
        parsed = urlsplit(url)
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
            return None
        port = parsed.port
    except ValueError:
        return None
    return (
        parsed.scheme.lower(),
        parsed.hostname.casefold(),
        port if port is not None else (443 if parsed.scheme.lower() == "https" else 80),
    )


class _SameOriginRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Allow provider redirects only when the request remains at the same origin."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if _http_origin(req.full_url) != _http_origin(newurl):
            raise urllib.error.URLError(_CROSS_ORIGIN_REDIRECT_BLOCKED)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open_provider_request(request: urllib.request.Request, timeout: float):
    # Provider requests may contain source text and credentials. Do not let the
    # default urllib opener forward either to a redirect destination.
    opener = urllib.request.build_opener(_SameOriginRedirectHandler())
    return opener.open(request, timeout=timeout)


def _safe_transport_failure(error: Exception, fallback: str) -> str:
    if (
        isinstance(error, urllib.error.URLError)
        and error.reason == _CROSS_ORIGIN_REDIRECT_BLOCKED
    ):
        return _CROSS_ORIGIN_REDIRECT_BLOCKED
    return fallback


def _validate_provider_endpoint(endpoint: str, provider_name: str) -> None:
    try:
        parsed = urlsplit(endpoint)
        scheme = parsed.scheme.lower()
        hostname = parsed.hostname
    except ValueError:
        hostname = None
        scheme = ""
    if scheme not in {"http", "https"} or not hostname:
        raise ValueError(f"{provider_name} endpoint must use http or https")
    if scheme == "http":
        host = hostname.rstrip(".").casefold()
        try:
            loopback = ipaddress.ip_address(host).is_loopback
        except ValueError:
            loopback = host == "localhost"
        if not loopback:
            raise ValueError(
                f"{provider_name} endpoint must use HTTPS unless it targets loopback"
            )


def _developer_prompt(request: TaskRequest) -> str:
    parts = [f"Developer task: {request.task_type.value}", request.instruction]
    if request.context.active_file:
        parts.append(f"Active file: {request.context.active_file}")
    if request.context.selected_text:
        parts.append("Developer context:\n" + request.context.selected_text)
    return "\n\n".join(parts)


def _require_provider_text(value: object, provider_name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RuntimeError(f"{provider_name} returned no usable text.")
    return value


class DeterministicProvider:
    def execute(self, request: TaskRequest, model: ModelDescriptor) -> dict[str, Any]:
        source = request.context.selected_text or ""
        if request.task_type.value == "review" and request.governance_metadata.get("guardian_proof_review"):
            try:
                evidence = json.loads(source)
            except (TypeError, ValueError, json.JSONDecodeError):
                evidence = {}
            execution = evidence.get("execution") if isinstance(evidence, dict) else {}
            guardian = evidence.get("guardian") if isinstance(evidence, dict) else {}
            runtime = evidence.get("runtime_evidence") if isinstance(evidence, dict) else {}
            capabilities = runtime.get("capabilities") if isinstance(runtime, dict) else {}
            effects = runtime.get("effects") if isinstance(runtime, dict) else []
            outcome = "succeeded" if isinstance(execution, dict) and execution.get("status") == "ok" else "failed"
            tracked = isinstance(guardian, dict) and guardian.get("program_baseline") == "tracked"
            attested = bool(evidence.get("local_attestation_recorded")) if isinstance(evidence, dict) else False
            granted = [
                str(name)
                for name, allowed in (capabilities.items() if isinstance(capabilities, dict) else ())
                if allowed is True
            ]
            observed = []
            for item in effects if isinstance(effects, list) else ():
                if not isinstance(item, dict):
                    continue
                identifier = item.get("effect")
                if not identifier:
                    identifier = f"{item.get('scope', 'unknown')}.{item.get('operation', 'unknown')}"
                observed.append(f"{identifier} {item.get('outcome', 'unknown')}")
            return {
                "summary": (
                    f"Guardian Proof Mode review (local): the verified Native Core execution {outcome}; "
                    f"granted capabilities were {', '.join(granted) if granted else 'none'}; "
                    f"observed effects were {', '.join(observed) if observed else 'none recorded'}; "
                    f"the program is {'baseline-tracked' if tracked else 'not confirmed as baseline-tracked'}; "
                    f"a local Guardian attestation {'is recorded' if attested else 'is not recorded'}. "
                    "No AGENT.ACTION or causal link from an AI request to this execution is established. "
                    "This advisory review does not add signer identity, remote attestation, machine "
                    "integrity, or new trust to the receipt."
                ),
                "status": "ok",
            }
        if request.task_type.value == "explain" and source:
            from .deterministic import explain_source
            return {"summary": "Explanation (local): " + explain_source(source, str(request.governance_metadata.get("style") or "simple")), "status": "ok"}
        if request.task_type.value == "suggest" and source:
            from .deterministic import suggest_source
            return {"summary": suggest_source(source), "status": "ok"}
        files = ", ".join(request.target_files) or request.context.active_file or "the supplied context"
        verb = request.task_type.value.replace("_", " ")
        return {"summary": f"Local deterministic {verb} analysis for {files}.", "status": "ok"}


class OllamaProvider:
    def execute(self, request: TaskRequest, model: ModelDescriptor) -> dict[str, Any]:
        from sona.ai.ollama_integration import OllamaIntegration
        backend = OllamaIntegration(
            model=model.provider_model_name,
            host=model.configuration.get("host"),
            timeout=float(model.configuration.get("timeout", 30.0)),
        )
        maximum_tokens = maximum_output_tokens_for(request.task_type)
        values = backend.generate_completion(
            _developer_prompt(request), max_new_tokens=maximum_tokens
        )
        text = values[0] if values else ""
        if str(text).startswith("Error:"):
            raise RuntimeError(str(text))
        return {"summary": _require_provider_text(text, "Ollama"), "status": "ok"}


class JsonHttpProvider:
    def __init__(self, *, endpoint: str, api_key: str | None = None, timeout: float = 30.0, maximum_response_bytes: int = 2_000_000):
        _validate_provider_endpoint(endpoint, "provider")
        self.endpoint = endpoint
        self.api_key = api_key
        self.timeout = timeout
        self.maximum_response_bytes = maximum_response_bytes

    def execute(self, request: TaskRequest, model: ModelDescriptor) -> dict[str, Any]:
        payload = json.dumps({
            "model": model.provider_model_name,
            "messages": [{"role": "user", "content": _developer_prompt(request)}],
            "max_tokens": maximum_output_tokens_for(request.task_type),
            "stream": False,
        }).encode()
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
            headers["api-key"] = self.api_key
        req = urllib.request.Request(self.endpoint, data=payload, headers=headers, method="POST")
        try:
            with _open_provider_request(req, self.timeout) as response:
                body = response.read(self.maximum_response_bytes + 1)
                if len(body) > self.maximum_response_bytes:
                    raise RuntimeError("provider response exceeded the configured byte limit")
                data = json.loads(body.decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            raise RuntimeError(
                _safe_transport_failure(exc, "Provider request failed safely.")
            ) from None
        if isinstance(data, dict) and data.get("error"):
            raise RuntimeError("Provider returned an error.")
        text = data.get("response")
        if text is None:
            choices = data.get("choices") or []
            text = choices[0].get("message", {}).get("content") if choices else None
        return {
            "summary": _require_provider_text(text, "Provider"),
            "status": "ok",
            "raw_metadata": {"has_usage": bool(data.get("usage"))},
        }


class HuggingFaceEndpointProvider:
    """Bounded adapter for an explicitly configured Hugging Face endpoint."""

    def __init__(self, *, endpoint: str, api_key: str | None = None, timeout: float = 30.0, maximum_response_bytes: int = 2_000_000):
        _validate_provider_endpoint(endpoint, "Hugging Face")
        self.endpoint = endpoint
        self.api_key = api_key
        self.timeout = timeout
        self.maximum_response_bytes = maximum_response_bytes

    def execute(self, request: TaskRequest, model: ModelDescriptor) -> dict[str, Any]:
        payload = json.dumps({
            "inputs": _developer_prompt(request),
            "parameters": {
                "max_new_tokens": maximum_output_tokens_for(request.task_type),
                "return_full_text": False,
            },
        }).encode()
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(self.endpoint, data=payload, headers=headers, method="POST")
        try:
            with _open_provider_request(req, self.timeout) as response:
                body = response.read(self.maximum_response_bytes + 1)
                if len(body) > self.maximum_response_bytes:
                    raise RuntimeError("Hugging Face response exceeded the configured byte limit")
                data = json.loads(body.decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            raise RuntimeError(_safe_transport_failure(exc, "Hugging Face endpoint request failed safely.")) from None
        if isinstance(data, list) and data:
            text = data[0].get("generated_text") if isinstance(data[0], dict) else data[0]
        elif isinstance(data, dict):
            if data.get("error"):
                raise RuntimeError("Hugging Face endpoint returned an error.")
            text = data.get("generated_text")
        else:
            text = None
        return {"summary": _require_provider_text(text, "Hugging Face"), "status": "ok"}


class HuggingFaceLocalProvider:
    def execute(self, request: TaskRequest, model: ModelDescriptor) -> dict[str, Any]:
        path = existing_local_model_path(model.configuration)
        if path is None:
            raise RuntimeError("local Hugging Face model path does not exist")
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline
        except ImportError as exc:
            raise RuntimeError('Hugging Face local inference requires: pip install "sona-lang[huggingface]"') from exc
        tokenizer = AutoTokenizer.from_pretrained(str(path), local_files_only=True)
        local_model = AutoModelForCausalLM.from_pretrained(str(path), local_files_only=True)
        generator = pipeline("text-generation", model=local_model, tokenizer=tokenizer)
        result = generator(
            _developer_prompt(request),
            max_new_tokens=maximum_output_tokens_for(request.task_type),
        )
        text = result[0].get("generated_text") if result and isinstance(result[0], dict) else None
        return {"summary": _require_provider_text(text, "Local Hugging Face"), "status": "ok"}
