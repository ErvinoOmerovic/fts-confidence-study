"""Provider-specific model runtime operations.

This module is the single boundary between provider configuration and the SDKs used
for inference. Callers should work with ``ModelClient`` rather than branching on a
provider type themselves.
"""

from typing import Any

from .client import ModelClient, OllamaModelClient, OpenAICompatibleModelClient
from .config import ModelConfig, ProviderConfig, ensure_provider_kwargs


def create_model_client(provider: ProviderConfig) -> ModelClient:
    """Create an inference client for a configured provider."""
    match provider.type:
        case "ollama":
            return OllamaModelClient(base_url=provider.base_url)
        case "openai":
            return OpenAICompatibleModelClient(**ensure_provider_kwargs(provider))
        case _:
            raise ValueError(f"Unsupported provider type '{provider.type}'.")


def create_request_kwargs(
    provider: ProviderConfig,
    model: ModelConfig,
    *,
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> dict[str, Any]:
    """Adapt configured and per-request generation options to a provider SDK."""
    request_body = _merge_request_bodies(provider.request_body, model.request_body)
    if provider.type == "ollama":
        options = dict(request_body.get("options", {}))
        if temperature is not None:
            options["temperature"] = temperature
        if max_tokens is not None:
            options["num_predict"] = max_tokens
        if options:
            request_body["options"] = options
        return request_body
    if provider.type == "openai":
        request_kwargs: dict[str, Any] = (
            {"extra_body": request_body} if request_body else {}
        )
        if temperature is not None:
            request_kwargs["temperature"] = temperature
        if max_tokens is not None:
            request_kwargs["max_tokens"] = max_tokens
        return request_kwargs
    raise ValueError(f"Unsupported provider type '{provider.type}'.")


def _merge_request_bodies(
    defaults: dict[str, Any], overrides: dict[str, Any]
) -> dict[str, Any]:
    merged = dict(defaults)
    for key, value in overrides.items():
        existing = merged.get(key)
        if isinstance(existing, dict) and isinstance(value, dict):
            merged[key] = _merge_request_bodies(existing, value)
        else:
            merged[key] = value
    return merged


def pull_model(provider: ProviderConfig, model_name: str) -> None:
    """Ensure an Ollama model is available locally."""
    if provider.type != "ollama":
        raise ValueError(f"Provider '{provider.name}' does not support model pulling.")
    OllamaModelClient(base_url=provider.base_url).client.pull(model_name)
