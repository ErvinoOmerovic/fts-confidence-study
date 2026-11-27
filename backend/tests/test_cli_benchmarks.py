import pytest
from datasets import Dataset

import main
from src import Benchmark
from src.cli import benchmarks as cli_benchmarks


CONFIG = """
[[benchmark]]
name = "alpha"
ds_hf = {path = "alpha"}
system_prompt = "system"
size = 4

[[benchmark]]
name = "beta"
ds_hf = {path = "beta"}
system_prompt = "system"

[[benchmark]]
name = "gamma"
ds_hf = {path = "gamma"}
system_prompt = "system"
ignore = true
"""


@pytest.fixture
def config_path(tmp_path):
    path = tmp_path / "benchmarks.toml"
    path.write_text(CONFIG)
    return path


@pytest.fixture
def loaded_datasets(monkeypatch) -> list[str]:
    """Replaces the HF download with a toy dataset and records which datasets were loaded."""
    loaded: list[str] = []

    def fake_load_dataset(path: str, **kwargs):
        loaded.append(path)
        return Dataset.from_dict(
            {
                "question": [f"{path} Q{i}" for i in range(10)],
                "answer": [f"A{i}" for i in range(10)],
            }
        )

    monkeypatch.setattr(cli_benchmarks, "load_dataset", fake_load_dataset)
    return loaded


def _stored_sizes(path) -> dict[tuple[str, str], int]:
    sizes = {}
    for name in ("alpha", "beta", "gamma"):
        for modulation in ("", "test"):
            if Benchmark.IsBenchmark(name, path, modulation):
                loaded = Benchmark.Load(name, path, modulation, prefer_latest=True)
                sizes[(name, modulation or "plain")] = len(loaded)
    return sizes


def test_creates_benchmarks_with_configured_size(
    tmp_path, config_path, loaded_datasets
):
    cli_benchmarks.create_benchmarks_from_config(
        config_path, tmp_path, benchmarks=["alpha", "beta"]
    )

    assert loaded_datasets == ["alpha", "beta"]
    assert _stored_sizes(tmp_path) == {("alpha", "plain"): 4, ("beta", "plain"): 10}


def test_creates_only_selected_benchmarks(tmp_path, config_path, loaded_datasets):
    cli_benchmarks.create_benchmarks_from_config(
        config_path, tmp_path, benchmarks=["beta"], modulations=["test"]
    )

    assert loaded_datasets == ["beta"]
    assert _stored_sizes(tmp_path) == {("beta", "plain"): 10, ("beta", "test"): 10}


def test_ignored_benchmark_cannot_be_selected(tmp_path, config_path, loaded_datasets):
    with pytest.raises(ValueError, match="marked as 'ignore' cannot be selected: gamma"):
        cli_benchmarks.create_benchmarks_from_config(
            config_path, tmp_path, benchmarks=["alpha", "gamma"]
        )

    assert loaded_datasets == []


def test_empty_benchmark_selection_is_rejected(tmp_path, config_path, loaded_datasets):
    with pytest.raises(ValueError, match="at least one benchmark"):
        cli_benchmarks.create_benchmarks_from_config(
            config_path, tmp_path, benchmarks=[]
        )

    assert loaded_datasets == []


def test_unknown_benchmark_is_rejected_before_creating_anything(
    tmp_path, config_path, loaded_datasets
):
    with pytest.raises(
        ValueError, match=r"Unknown benchmark\(s\): missing\. Available: alpha, beta$"
    ):
        cli_benchmarks.create_benchmarks_from_config(
            config_path, tmp_path, benchmarks=["alpha", "missing"]
        )

    assert loaded_datasets == []


def test_max_size_overrides_configured_size(tmp_path, config_path, loaded_datasets):
    cli_benchmarks.create_benchmarks_from_config(
        config_path,
        tmp_path,
        benchmarks=["alpha", "beta"],
        modulations=["test"],
        max_size=6,
    )

    assert _stored_sizes(tmp_path) == {
        ("alpha", "plain"): 6,
        ("alpha", "test"): 6,
        ("beta", "plain"): 6,
        ("beta", "test"): 6,
    }


def test_existing_variants_are_reused_when_large_enough(
    tmp_path, config_path, loaded_datasets
):
    cli_benchmarks.create_benchmarks_from_config(
        config_path, tmp_path, benchmarks=["beta"], modulations=["test"], max_size=5
    )
    cli_benchmarks.create_benchmarks_from_config(
        config_path, tmp_path, benchmarks=["beta"], modulations=["test"], max_size=3
    )

    assert loaded_datasets == ["beta"]
    assert _stored_sizes(tmp_path) == {("beta", "plain"): 5, ("beta", "test"): 5}


def test_existing_variants_are_recreated_when_too_small(
    tmp_path, config_path, loaded_datasets
):
    cli_benchmarks.create_benchmarks_from_config(
        config_path, tmp_path, benchmarks=["beta"], modulations=["test"], max_size=3
    )
    cli_benchmarks.create_benchmarks_from_config(
        config_path, tmp_path, benchmarks=["beta"], modulations=["test"], max_size=7
    )

    assert loaded_datasets == ["beta", "beta"]
    assert _stored_sizes(tmp_path) == {("beta", "plain"): 7, ("beta", "test"): 7}


def test_benchmark_command_passes_selection_and_size(monkeypatch):
    calls: list[dict] = []
    monkeypatch.setattr(
        main, "create_benchmarks_from_config", lambda **kwargs: calls.append(kwargs)
    )

    main.main(
        ["benchmark", "--benchmarks", "gsm8k", "mmlu", "--modulations", "de", "-n", "10"]
    )
    main.main(["benchmark", "--benchmarks", "gsm8k"])

    assert calls[0]["benchmarks"] == ["gsm8k", "mmlu"]
    assert calls[0]["modulations"] == ["de"]
    assert calls[0]["max_size"] == 10
    assert calls[1]["benchmarks"] == ["gsm8k"]
    assert calls[1]["max_size"] is None


def test_benchmark_command_requires_benchmarks(capsys):
    with pytest.raises(SystemExit):
        main.build_parser().parse_args(["benchmark"])
    assert "--benchmarks" in capsys.readouterr().err


@pytest.mark.parametrize(
    "command",
    [
        ["benchmark", "--benchmarks", "b"],
        ["evaluate", "--models", "m", "--benchmarks", "b", "--modulations", "plain"],
    ],
)
def test_sample_count_must_be_positive(command, capsys):
    parser = main.build_parser()
    assert parser.parse_args([*command, "-n", "1"]).n == 1

    with pytest.raises(SystemExit):
        parser.parse_args([*command, "-n", "0"])
    assert "must be a positive integer" in capsys.readouterr().err



def test_arc_configs_keep_splits_separate_and_survive_database_roundtrip(tmp_path, monkeypatch):
    from pathlib import Path

    calls = []

    def fake_load_dataset(**kwargs):
        calls.append(kwargs)
        return {
            split: Dataset.from_list([
                {"id": "source-1", "question": f"{split} question",
                 "choices": {"text": ["first", "second", "third"],
                             "label": ["3", "1", "2"]}, "answerKey": "1"}
            ])
            for split in ("validation", "test")
        }

    monkeypatch.setattr(cli_benchmarks, "load_dataset", fake_load_dataset)
    config = Path(__file__).parents[1] / "config" / "benchmarks.toml"
    cli_benchmarks.create_benchmarks_from_config(
        config, tmp_path, benchmarks=["arc_challenge_pilot", "arc_challenge"]
    )
    for name, split in [("arc_challenge_pilot", "validation"), ("arc_challenge", "test")]:
        benchmark = Benchmark.Load(name, tmp_path)
        assert benchmark[0].question == f"{split} question"
        assert benchmark[0].options == ("first", "second", "third")
        assert benchmark[0].answer == "2"
        assert benchmark.is_correct(benchmark[0], "[[2]]")
        assert not benchmark.is_correct(benchmark[0], "[[1]]")
    assert len(calls) == 2
    assert all(call == {"path": "allenai/ai2_arc", "name": "ARC-Challenge",
                        "revision": "210d026faf9955653af8916fad021475a3f00453"}
               for call in calls)
