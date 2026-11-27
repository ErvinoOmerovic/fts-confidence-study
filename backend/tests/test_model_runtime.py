import pytest

from src.models import ModelConfig, ProviderConfig
from src.models import runtime


def test_create_request_kwargs_adapts_provider_request_bodies():
    model = ModelConfig(
        name="model",
        provider="provider",
        model="upstream-model",
        request_body={"reasoning": {"enabled": True}},
    )

    assert runtime.create_request_kwargs(
        ProviderConfig(name="ollama", type="ollama"), model
    ) == {"reasoning": {"enabled": True}}
    assert runtime.create_request_kwargs(
        ProviderConfig(name="openai", type="openai"), model
    ) == {"extra_body": {"reasoning": {"enabled": True}}}


def test_create_request_kwargs_adapts_generation_options():
    ollama_model = ModelConfig(
        name="model",
        provider="ollama",
        model="upstream-model",
        request_body={"think": True, "options": {"top_p": 0.9}},
    )
    openai_model = ModelConfig(
        name="model",
        provider="openai",
        model="upstream-model",
        request_body={"provider": {"order": ["preferred-provider"]}},
    )

    assert runtime.create_request_kwargs(
        ProviderConfig(name="ollama", type="ollama"),
        ollama_model,
        temperature=0.7,
        max_tokens=100,
    ) == {
        "think": True,
        "options": {"top_p": 0.9, "temperature": 0.7, "num_predict": 100},
    }
    assert runtime.create_request_kwargs(
        ProviderConfig(
            name="openai",
            type="openai",
            request_body={"provider": {"require_parameters": True}},
        ),
        openai_model,
        temperature=0.7,
        max_tokens=100,
    ) == {
        "extra_body": {
            "provider": {
                "require_parameters": True,
                "order": ["preferred-provider"],
            }
        },
        "temperature": 0.7,
        "max_tokens": 100,
    }


def test_create_model_client_selects_provider_adapter(monkeypatch):
    created: dict[str, object] = {}

    class FakeOllamaClient:
        def __init__(self, *, base_url):
            created["ollama"] = base_url

    class FakeOpenAIClient:
        def __init__(self, **kwargs):
            created["openai"] = kwargs

    monkeypatch.setattr(runtime, "OllamaModelClient", FakeOllamaClient)
    monkeypatch.setattr(runtime, "OpenAICompatibleModelClient", FakeOpenAIClient)

    runtime.create_model_client(ProviderConfig(name="ollama", type="ollama", base_url="http://ollama"))
    runtime.create_model_client(
        ProviderConfig(name="openai", type="openai", base_url="http://openai/v1")
    )

    assert created == {
        "ollama": "http://ollama",
        "openai": {"base_url": "http://openai/v1"},
    }


def test_runtime_rejects_unsupported_provider_type():
    provider = ProviderConfig(name="unsupported", type="unsupported")
    model = ModelConfig(
        name="model",
        provider="unsupported",
        model="model",
        request_body={"option": True},
    )

    with pytest.raises(ValueError, match="Unsupported provider type"):
        runtime.create_model_client(provider)
    with pytest.raises(ValueError, match="Unsupported provider type"):
        runtime.create_request_kwargs(provider, model)
    with pytest.raises(ValueError, match="does not support model pulling"):
        runtime.pull_model(provider, "model")


def test_pull_model_uses_ollama_adapter(monkeypatch):
    pulled: list[str] = []

    class FakeOllamaClient:
        def __init__(self, *, base_url):
            assert base_url == "http://ollama"
            self.client = self

        def pull(self, model_name):
            pulled.append(model_name)

    monkeypatch.setattr(runtime, "OllamaModelClient", FakeOllamaClient)

    runtime.pull_model(
        ProviderConfig(name="ollama", type="ollama", base_url="http://ollama"),
        "model",
    )

    assert pulled == ["model"]
