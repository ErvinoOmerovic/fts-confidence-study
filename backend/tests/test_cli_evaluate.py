from src.cli import evaluate
from src.models import ModelConfig


def test_cli_evaluation_delegates_to_shared_runner(tmp_path, monkeypatch):
    calls: list[dict] = []

    def fake_runner(**kwargs):
        calls.append(kwargs)
        callback = kwargs["progress_callback"]
        callback(
            {
                "event": "combination_started",
                "benchmark": "math",
                "modulation": "plain",
                "seed": 0,
                "model": "model",
                "total": 1,
            }
        )
        callback({"event": "sample_completed", "item": 1})
        callback({"event": "job_completed"})

    monkeypatch.setattr(evaluate, "run_evaluation_service", fake_runner)

    evaluate.run_evaluation(
        provider_name="provider",
        models=[ModelConfig(name="model", provider="provider", model="model")],
        benchmarks=["math"],
        modulations=["plain"],
        seeds=[3, 4],
        max_size=10,
        result_path=tmp_path / "results.db",
        benchmark_path=tmp_path / "benchmarks.db",
        status_path=tmp_path / "status.log",
        model_config_path=tmp_path / "models.toml",
    )

    assert calls[0]["provider_name"] == "provider"
    assert calls[0]["database_path"] == tmp_path / "results.db"
    assert calls[0]["seeds"] == [3, 4]
    assert "retry_rows" not in calls[0]
    assert "100 %" in (tmp_path / "status.log").read_text()
