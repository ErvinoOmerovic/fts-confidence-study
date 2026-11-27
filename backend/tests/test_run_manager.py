from threading import Event
from time import sleep

from src.evaluation.paths import EvaluationPaths
from src.evaluation.run_config import RunConfig
from src.api import run_manager


class FakeRegistry:
    def resolve_models(self, provider, names):
        assert provider == "openrouter"
        assert names == ["model"]
        return []


def test_run_manager_tracks_progress_from_shared_evaluator(tmp_path, monkeypatch):
    paths = EvaluationPaths(
        benchmark_path=tmp_path / "benchmarks.db",
        database_path=tmp_path / "results.db",
        model_config_path=tmp_path / "models.toml",
        judge_config_path=tmp_path / "judges.toml",
    )
    completed = Event()

    def evaluator(**kwargs):
        assert kwargs["parallel"] is True
        assert kwargs["parallel_workers"] == 3
        assert kwargs["diagnostic_capture"] is True
        callback = kwargs["progress_callback"]
        callback({"event": "job_started", "total": 1})
        callback(
            {
                "event": "diagnostic",
                "stage": "provider_request",
                "sample_index": 0,
                "payload": {"model": "model"},
            }
        )
        callback(
            {
                "event": "combination_started",
                "key": "benchmark|plain|model",
                "benchmark": "benchmark",
                "modulation": "plain",
                "model": "model",
                "total": 1,
            }
        )
        callback(
            {
                "event": "request_started",
                "key": "benchmark|plain|model",
                "sample_index": 0,
                "benchmark": "benchmark",
                "modulation": "plain",
                "model": "model",
            }
        )
        callback(
            {
                "event": "request_finished",
                "key": "benchmark|plain|model",
                "sample_index": 0,
                "duration_seconds": 1.25,
                "state": "completed",
                "error_message": None,
            }
        )
        callback(
            {
                "event": "sample_completed",
                "key": "benchmark|plain|model",
                "item": 1,
            }
        )
        completed.set()

    monkeypatch.setattr(run_manager, "_paths", lambda: paths)
    def fail_if_persisted(*_):
        raise AssertionError("diagnostics were persisted")

    monkeypatch.setattr(run_manager, "get_database_path", lambda: paths.database_path)
    monkeypatch.setattr(run_manager, "diagnostics_logging_enabled", lambda: False)
    monkeypatch.setattr(run_manager, "append_debug_event", fail_if_persisted)
    monkeypatch.setattr(run_manager, "load_model_registry", lambda _: FakeRegistry())
    manager = run_manager.RunManager(evaluator=evaluator)

    manager._enqueue(
        RunConfig(
            provider="openrouter",
            models=["model"],
            benchmarks=["benchmark"],
            modulations=["plain"],
            parallel=True,
            parallel_workers=3,
            diagnostic_capture=True,
        )
    )

    assert completed.wait(timeout=1)
    for _ in range(100):
        status = manager.status()
        if status["state"] == "done":
            break
        sleep(0.01)
    assert status["state"] == "done"
    assert status["last_finished"]["overall"] == {"completed": 1, "total": 1}
    assert status["last_finished"]["current"]["item"] == 1
    assert status["last_finished"]["requests"][0]["state"] == "completed"
    assert status["last_finished"]["requests"][0]["duration_seconds"] == 1.25
    assert status["last_finished"]["diagnostic_events"][0]["stage"] == "provider_request"


def test_submit_error_rerun_preserves_parallel_settings(tmp_path, monkeypatch):
    paths = EvaluationPaths(
        benchmark_path=tmp_path / "benchmarks.db",
        database_path=tmp_path / "results.db",
        model_config_path=tmp_path / "models.toml",
        judge_config_path=tmp_path / "judges.toml",
    )
    captured = {}
    retry_row = {
        "result_id": 12,
        "model": "model",
        "benchmark": "benchmark",
        "modulation": "plain",
        "seed": 0,
    }
    monkeypatch.setattr(run_manager, "_paths", lambda: paths)
    monkeypatch.setattr(run_manager, "get_results_for_retry", lambda *_: [retry_row])
    monkeypatch.setattr(run_manager, "infer_provider", lambda *_: "openrouter")
    monkeypatch.setattr(run_manager, "validate_run_config", lambda *_: None)
    manager = run_manager.RunManager(evaluator=lambda **_: None)

    def enqueue(config):
        captured["config"] = config
        return {"job_id": "job", "state": "queued", "queue_position": 1}

    monkeypatch.setattr(manager, "_enqueue", enqueue)

    manager.submit_error_rerun(
        result_ids=[12],
        parallel=True,
        parallel_workers=3,
    )

    config = captured["config"]
    assert config.retry_result_ids == [12]
    assert config.seeds == [0]
    assert config.parallel is True
    assert config.parallel_workers == 3


def test_run_manager_reports_active_and_queued_resume_runs():
    manager = run_manager.RunManager(evaluator=lambda **_: None)
    active = run_manager.RunJob(
        job_id="active",
        config=RunConfig(
            provider="provider",
            models=["model"],
            benchmarks=["benchmark"],
            modulations=["plain"],
        ),
        state="running",
        run_ids=[7],
    )
    queued = run_manager.RunJob(
        job_id="queued",
        config=RunConfig(
            provider="provider",
            models=["model"],
            benchmarks=["benchmark"],
            modulations=["plain"],
            resume_run_id=8,
        ),
    )
    manager._active = active
    manager._queue.append(queued)

    assert manager.has_active_run(7) is True
    assert manager.has_active_run(8) is True
    assert manager.has_active_run(9) is False
