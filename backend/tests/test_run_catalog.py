from datasets import Dataset

from src import Benchmark
from src.evaluation.paths import EvaluationPaths
from src.evaluation.run_catalog import discover_run_options


def test_run_catalog_deduplicates_benchmark_modulations(tmp_path):
    benchmark_path = tmp_path / "benchmarks.db"
    dataset = Dataset.from_dict({"question": ["Q"], "answer": ["A"]})
    Benchmark("toy", dataset, "Old prompt").save(benchmark_path)
    Benchmark("toy", dataset, "New prompt", answer_extraction="last_line").save(
        benchmark_path
    )

    model_config_path = tmp_path / "models.toml"
    model_config_path.write_text(
        """
[providers.test]
type = "openai"

[[models]]
name = "model"
provider = "test"
""".strip()
    )
    options = discover_run_options(
        EvaluationPaths(
            benchmark_path=benchmark_path,
            database_path=tmp_path / "results.db",
            model_config_path=model_config_path,
            judge_config_path=tmp_path / "judges.toml",
        )
    )

    assert options["benchmarks"] == {"toy": ["plain"]}
