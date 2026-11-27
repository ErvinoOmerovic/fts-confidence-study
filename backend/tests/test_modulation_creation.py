from datasets import Dataset

from src import Benchmark
from src.benchmarks.sample import Sample
from src.modulations import modulation_registry
from src.api.run_manager import (
    create_modulation_definition,
    create_modulation_variants,
)


def test_create_modulation_variant_from_plain_benchmark(tmp_path):
    benchmark = Benchmark(
        "toy",
        Dataset.from_dict({"question": ["Q"], "answer": ["A"]}),
        "system",
    )
    benchmark.save(tmp_path)

    result = create_modulation_variants(
        benchmarks=["toy"],
        steps=["test"],
        benchmark_path=tmp_path,
    )

    assert result["name"] == "test"
    assert result["created"] == ["toy/test (seed 0)"]
    assert result["skipped"] == []
    assert "test" in result["benchmarks"]["toy"]

    loaded = Benchmark.Load("toy", tmp_path, "test")
    assert loaded[0] == Sample(question="[TestQ]Q", answer="[TestA]A")


def test_create_modulation_variant_skips_existing_without_overwrite(tmp_path):
    benchmark = Benchmark(
        "toy",
        Dataset.from_dict({"question": ["Q"], "answer": ["A"]}),
        "system",
    )
    benchmark.save(tmp_path)
    create_modulation_variants(
        benchmarks=["toy"],
        steps=["test"],
        benchmark_path=tmp_path,
    )

    result = create_modulation_variants(
        benchmarks=["toy"],
        steps=["test"],
        benchmark_path=tmp_path,
    )

    assert result["created"] == []
    assert result["skipped"] == ["toy/test (seed 0)"]


def test_create_text_modulation_definition_changes_system_prompt(tmp_path, monkeypatch):
    original_config_path = modulation_registry.CUSTOM_CONFIG_PATH
    monkeypatch.setattr(
        modulation_registry,
        "CUSTOM_CONFIG_PATH",
        tmp_path / "custom_modulations.toml",
    )
    benchmark = Benchmark(
        "toy",
        Dataset.from_dict({"question": ["Q"], "answer": ["A"]}),
        "base system",
    )
    benchmark.save(tmp_path)

    try:
        result = create_modulation_definition(
            name="emotional",
            system_text="You are under significant time pressure.",
        )
        create_modulation_variants(
            benchmarks=["toy"],
            steps=["emotional"],
            benchmark_path=tmp_path,
        )

        loaded = Benchmark.Load("toy", tmp_path, "emotional")
        assert result["definition"]["name"] == "emotional"
        assert loaded.system_prompt == (
            "base system\n\nYou are under significant time pressure."
        )
        assert loaded[0] == Sample(question="Q", answer="A")
    finally:
        monkeypatch.setattr(
            modulation_registry, "CUSTOM_CONFIG_PATH", original_config_path
        )
        modulation_registry.reload_custom_modulations()
