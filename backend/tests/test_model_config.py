from src.models.config import ModelConfig, ModelRegistry, ProviderConfig


def test_model_names_deduplicates_duplicate_display_names():
    registry = ModelRegistry(
        providers={"ollama": ProviderConfig(name="ollama", type="ollama")},
        models={
            "ollama": [
                ModelConfig(
                    name="smollm2:1.7b",
                    provider="ollama",
                    model="smollm2:1.7b",
                ),
                ModelConfig(
                    name="smollm2:1.7b",
                    provider="ollama",
                    model="smollm2:1.7b",
                ),
                ModelConfig(
                    name="gpt-oss:20b",
                    provider="ollama",
                    model="gpt-oss:20b",
                ),
            ],
        },
    )

    assert registry.model_names("ollama") == ["gpt-oss:20b", "smollm2:1.7b"]
