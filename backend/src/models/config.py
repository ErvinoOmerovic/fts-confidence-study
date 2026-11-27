from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
import tomllib


@dataclass(frozen=True)
class ProviderConfig:
    name: str
    type: str
    base_url: str | None = None
    api_key: str | None = None
    api_key_env: str | None = None
    headers: dict[str, str] = field(default_factory=dict)
    request_body: dict[str, Any] = field(default_factory=dict)
    pull: bool = False
    timeout: float | None = None
    max_retries: int | None = None


@dataclass(frozen=True)
class ModelConfig:
    name: str
    provider: str
    model: str
    request_body: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ModelRegistry:
    providers: dict[str, ProviderConfig]
    models: dict[str, list[ModelConfig]]

    def provider_names(self) -> list[str]:
        return sorted(self.providers.keys())

    def model_names(self, provider: str) -> list[str]:
        if provider not in self.models:
            raise ValueError(f"Unknown provider '{provider}'.")
        return sorted({model.name for model in self.models[provider]})

    def resolve_models(self, provider: str, names: list[str]) -> list[ModelConfig]:
        if provider not in self.models:
            raise ValueError(f"Unknown provider '{provider}'.")

        available = {model.name: model for model in self.models[provider]}
        unknown = [name for name in names if name not in available]
        if unknown:
            raise ValueError(
                f"Unknown model(s) for provider '{provider}': {', '.join(unknown)}. "
                f"Available: {', '.join(sorted(available))}"
            )

        return [available[name] for name in names]


def load_model_registry(path: str | Path) -> ModelRegistry:
    path = Path(path)
    with path.open("rb") as f:
        raw = tomllib.load(f)

    providers_raw = raw.get("providers", {})
    providers = {
        name: ProviderConfig(
            name=name,
            type=spec["type"],
            base_url=spec.get("base_url"),
            api_key=spec.get("api_key"),
            api_key_env=spec.get("api_key_env"),
            headers=dict(spec.get("headers", {})),
            request_body=dict(spec.get("request_body", {})),
            pull=bool(spec.get("pull", False)),
            timeout=spec.get("timeout"),
            max_retries=spec.get("max_retries"),
        )
        for name, spec in providers_raw.items()
    }

    models: dict[str, list[ModelConfig]] = {name: [] for name in providers}
    for entry in raw.get("models", []):
        model = ModelConfig(
            name=entry["name"],
            provider=entry["provider"],
            model=entry.get("model", entry["name"]),
            request_body=dict(entry.get("request_body", {})),
        )
        if model.provider not in providers:
            raise ValueError(
                f"Model '{model.name}' references unknown provider '{model.provider}' "
                f"in '{path}'."
            )
        models[model.provider].append(model)

    return ModelRegistry(providers=providers, models=models)


def format_registry_listing(registry: ModelRegistry) -> str:
    lines: list[str] = []
    for provider_name in registry.provider_names():
        provider = registry.providers[provider_name]
        models = registry.model_names(provider_name)
        lines.append(f"{provider_name} ({provider.type})")
        for model in models:
            lines.append(f"  - {model}")
    return "\n".join(lines)


def ensure_provider_kwargs(provider: ProviderConfig) -> dict[str, Any]:
    out: dict[str, Any] = {}
    if provider.base_url:
        out["base_url"] = provider.base_url
    if provider.api_key:
        out["api_key"] = provider.api_key
    if provider.api_key_env:
        out["api_key_env"] = provider.api_key_env
    if provider.headers:
        out["default_headers"] = provider.headers
    if provider.timeout is not None:
        out["timeout"] = provider.timeout
    if provider.max_retries is not None:
        out["max_retries"] = provider.max_retries
    return out
