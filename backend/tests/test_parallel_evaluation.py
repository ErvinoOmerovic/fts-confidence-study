from threading import Barrier, BrokenBarrierError, Lock
from time import sleep

from datasets import Dataset

import src
from src.evaluation import runner
from src.evaluation.judge_config import JudgeRegistry
from src.models import ChatResponse, ModelClient
from src.models.config import ModelConfig, ModelRegistry, ProviderConfig


class ConcurrentClient(ModelClient):
    def __init__(self, barrier: Barrier) -> None:
        self.barrier = barrier
        self.lock = Lock()
        self.timed_out = False

    def generate(self, model, messages, **kwargs):
        try:
            self.barrier.wait(timeout=5)
        except BrokenBarrierError:
            with self.lock:
                self.timed_out = True
        return ChatResponse(content="answer")


def test_parallel_map_uses_configured_worker_limit():
    lock = Lock()
    active = 0
    maximum_active = 0

    def work(index: int) -> int:
        nonlocal active, maximum_active
        with lock:
            active += 1
            maximum_active = max(maximum_active, active)
        sleep(0.03)
        with lock:
            active -= 1
        return index

    results = list(runner._parallel_map(work, range(12), workers=3))

    assert sorted(results) == list(range(12))
    assert maximum_active == 3


def test_openrouter_worker_pool_spans_combinations(tmp_path, monkeypatch):
    benchmark_path = tmp_path / "benchmarks.db"
    results_path = tmp_path / "results.db"
    dataset = Dataset.from_dict(
        {"question": ["q0", "q1"], "answer": ["answer", "answer"]}
    )
    for modulation in ("en", "de"):
        src.Benchmark("toy", dataset, "Answer.", _modulation=modulation).save(
            benchmark_path
        )

    provider = ProviderConfig(name="openrouter", type="openai")
    models = [
        ModelConfig(
            name=f"model-{index}",
            provider="openrouter",
            model=f"model-{index}",
        )
        for index in range(3)
    ]
    registry = ModelRegistry(
        providers={"openrouter": provider},
        models={"openrouter": models},
    )
    client = ConcurrentClient(Barrier(3))
    monkeypatch.setattr(runner, "load_model_registry", lambda path: registry)
    monkeypatch.setattr(
        runner, "load_judge_registry", lambda path: JudgeRegistry(judges={})
    )
    monkeypatch.setattr(runner, "create_model_client", lambda provider: client)
    monkeypatch.setattr(
        runner, "create_request_kwargs", lambda provider, model, **overrides: {}
    )

    runner.run_evaluation(
        provider_name="openrouter",
        models=models,
        benchmarks=["toy"],
        modulations=["en", "de"],
        max_size=None,
        benchmark_path=benchmark_path,
        database_path=results_path,
        model_config_path=tmp_path / "models.toml",
        parallel=True,
        parallel_workers=6,
    )

    assert not client.timed_out
    connection, cursor = src.connect_to_result_database(results_path)
    try:
        assert cursor.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 6
        assert cursor.execute("SELECT COUNT(*) FROM results").fetchone()[0] == 12
    finally:
        connection.close()


def test_parallel_evaluation_rejects_non_openrouter_provider(tmp_path, monkeypatch):
    provider = ProviderConfig(name="local", type="openai")
    registry = ModelRegistry(providers={"local": provider}, models={"local": []})
    monkeypatch.setattr(runner, "load_model_registry", lambda path: registry)
    monkeypatch.setattr(
        runner, "load_judge_registry", lambda path: JudgeRegistry(judges={})
    )

    try:
        runner.run_evaluation(
            provider_name="local",
            models=[],
            benchmarks=[],
            modulations=[],
            max_size=None,
            benchmark_path=tmp_path / "benchmarks.db",
            database_path=tmp_path / "results.db",
            model_config_path=tmp_path / "models.toml",
            parallel=True,
        )
    except ValueError as exc:
        assert "only available for openrouter" in str(exc)
    else:
        raise AssertionError("parallel evaluation should reject non-OpenRouter providers")
