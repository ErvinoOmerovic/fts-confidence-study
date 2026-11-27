import src
import pytest
from datasets import Dataset
from src.evaluation.judge_config import JudgeRegistry
from src.evaluation.runner import _create_or_resume_run
from src.models import ChatResponse, ModelClient
from src.models.config import ModelConfig, ModelRegistry, ProviderConfig


class StaticClient(ModelClient):
    def generate(self, model, messages, **kwargs):
        return ChatResponse(content="answer")


def test_create_or_resume_run_creates_new_run(tmp_path):
    con, cur = src.connect_to_result_database(tmp_path / "results.db")
    try:
        run_id = _create_or_resume_run(
            cur,
            resume_run_id=None,
            model_name="model-a",
            benchmark_name="bench",
            modulation="plain",
            seed=0,
            system_prompt="system",
            sample_start=0,
            sample_end=10,
            benchmark_size=100,
        )

        row = cur.execute(
            "SELECT model, benchmark, modulation, seed, sample_start, sample_end FROM runs"
        ).fetchone()
    finally:
        con.close()

    assert run_id == 1
    assert row == ("model-a", "bench", "plain", 0, 0, 10)


def test_create_or_resume_run_reuses_run_and_extends_sample_end(tmp_path):
    con, cur = src.connect_to_result_database(tmp_path / "results.db")
    try:
        cur.execute(
            """
            INSERT INTO runs (
                model, benchmark, modulation, system_prompt,
                sample_start, sample_end, benchmark_size, time_start
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("model-a", "bench", "plain", "system", 0, 10, 100, "now"),
        )
        con.commit()

        run_id = _create_or_resume_run(
            cur,
            resume_run_id=1,
            model_name="model-a",
            benchmark_name="bench",
            modulation="plain",
            seed=0,
            system_prompt="system",
            sample_start=10,
            sample_end=25,
            benchmark_size=100,
        )

        row = cur.execute(
            "SELECT COUNT(*), sample_start, sample_end FROM runs"
        ).fetchone()
    finally:
        con.close()

    assert run_id == 1
    assert row == (1, 0, 25)


def test_create_or_resume_run_rejects_mismatched_run(tmp_path):
    con, cur = src.connect_to_result_database(tmp_path / "results.db")
    try:
        cur.execute(
            """
            INSERT INTO runs (
                model, benchmark, modulation, system_prompt,
                sample_start, sample_end, benchmark_size, time_start
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("model-a", "bench", "plain", "system", 0, 10, 100, "now"),
        )
        con.commit()

        with pytest.raises(ValueError) as exc_info:
            _create_or_resume_run(
                cur,
                resume_run_id=1,
                model_name="model-b",
                benchmark_name="bench",
                modulation="plain",
                seed=0,
                system_prompt="system",
                sample_start=10,
                sample_end=25,
                benchmark_size=100,
            )
    finally:
        con.close()

    assert (
        str(exc_info.value)
        == "resume_run_id must match the selected model, benchmark, modulation, and seed."
    )


def test_create_or_resume_run_rejects_other_seed(tmp_path):
    con, cur = src.connect_to_result_database(tmp_path / "results.db")
    try:
        cur.execute(
            """
            INSERT INTO runs (
                model, benchmark, modulation, seed, system_prompt,
                sample_start, sample_end, benchmark_size, time_start
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ("model-a", "bench", "custom", 1, "system", 0, 10, 100, "now"),
        )
        con.commit()

        with pytest.raises(ValueError, match="seed"):
            _create_or_resume_run(
                cur,
                resume_run_id=1,
                model_name="model-a",
                benchmark_name="bench",
                modulation="custom",
                seed=2,
                system_prompt="system",
                sample_start=10,
                sample_end=25,
                benchmark_size=100,
            )
    finally:
        con.close()


def test_run_evaluation_persists_benchmark_sample_indices(tmp_path, monkeypatch):
    from src.evaluation import runner

    benchmark_path = tmp_path / "benchmarks.db"
    results_path = tmp_path / "results.db"
    src.Benchmark(
        "toy",
        Dataset.from_dict(
            {
                "question": ["q0", "q1", "q2"],
                "answer": ["answer", "answer", "answer"],
            }
        ),
        "Answer.",
    ).save(benchmark_path)
    provider = ProviderConfig(name="local", type="openai")
    model = ModelConfig(name="candidate", provider="local", model="candidate")
    registry = ModelRegistry(
        providers={"local": provider},
        models={"local": [model]},
    )
    monkeypatch.setattr(runner, "load_model_registry", lambda path: registry)
    monkeypatch.setattr(runner, "load_judge_registry", lambda path: JudgeRegistry(judges={}))
    monkeypatch.setattr(runner, "create_model_client", lambda provider: StaticClient())
    monkeypatch.setattr(
        runner,
        "create_request_kwargs",
        lambda provider, model, **overrides: {},
    )

    runner.run_evaluation(
        provider_name="local",
        models=[model],
        benchmarks=["toy"],
        modulations=["plain"],
        max_size=None,
        benchmark_path=benchmark_path,
        database_path=results_path,
        model_config_path=tmp_path / "models.toml",
        sample_start=1,
        sample_end=3,
    )

    connection, cursor = src.connect_to_result_database(results_path)
    try:
        indices = [row[0] for row in cursor.execute("SELECT sample_index FROM results")]
    finally:
        connection.close()

    assert indices == [1, 2]
