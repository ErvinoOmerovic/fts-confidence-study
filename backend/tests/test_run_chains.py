from threading import Event
from time import sleep

import pytest
from fastapi.testclient import TestClient

from src.api import run_manager
from src.api.app import app
from src.database import (
    create_run_chain,
    create_run_template,
    delete_run_chain,
    get_run_chain,
    list_run_jobs,
    list_run_templates,
    save_run_job,
    update_run_chain,
)
from src.evaluation.paths import EvaluationPaths
from src.evaluation.run_config import RunConfig


CONFIG = {
    "provider": "openrouter",
    "models": ["model"],
    "benchmarks": ["gsm8k"],
    "modulations": ["plain", "rude"],
    "sample_end": 10,
}


def _paths(tmp_path) -> EvaluationPaths:
    return EvaluationPaths(
        benchmark_path=tmp_path / "benchmarks.db",
        database_path=tmp_path / "results.db",
        model_config_path=tmp_path / "models.toml",
        judge_config_path=tmp_path / "judges.toml",
    )


def _wait_for(condition) -> None:
    for _ in range(200):
        if condition():
            return
        sleep(0.01)
    raise AssertionError("condition was not reached")


def test_templates_are_listed_by_name_and_names_are_unique(tmp_path):
    database_path = tmp_path / "results.db"
    create_run_template(database_path, name="tone", config=CONFIG)
    create_run_template(database_path, name="baseline", config=CONFIG)

    assert [template["name"] for template in list_run_templates(database_path)] == [
        "baseline",
        "tone",
    ]
    with pytest.raises(ValueError, match="already exists"):
        create_run_template(database_path, name="tone", config=CONFIG)


def test_updating_chain_steps_keeps_ids_of_retained_steps(tmp_path):
    database_path = tmp_path / "results.db"
    chain = create_run_chain(database_path, name="study")
    chain = update_run_chain(
        database_path,
        chain["id"],
        steps=[
            {"label": "first", "config": CONFIG},
            {"label": "second", "config": CONFIG},
        ],
    )
    first, second = chain["steps"]

    chain = update_run_chain(
        database_path,
        chain["id"],
        name="renamed",
        steps=[
            {"id": second["id"], "label": "second", "config": CONFIG},
            {"label": "third", "config": CONFIG},
        ],
    )

    assert chain["name"] == "renamed"
    assert [(step["label"], step["position"]) for step in chain["steps"]] == [
        ("second", 1),
        ("third", 2),
    ]
    assert chain["steps"][0]["id"] == second["id"]
    with pytest.raises(ValueError, match="do not belong"):
        update_run_chain(
            database_path,
            chain["id"],
            steps=[{"id": first["id"], "label": "first", "config": CONFIG}],
        )


def test_deleting_chain_removes_its_steps(tmp_path):
    database_path = tmp_path / "results.db"
    chain = create_run_chain(database_path, name="study")
    update_run_chain(
        database_path, chain["id"], steps=[{"label": "step", "config": CONFIG}]
    )

    assert delete_run_chain(database_path, chain["id"]) is True
    assert get_run_chain(database_path, chain["id"]) is None
    assert delete_run_chain(database_path, chain["id"]) is False


def test_chain_steps_run_in_order_and_report_their_jobs(tmp_path, monkeypatch):
    paths = _paths(tmp_path)
    monkeypatch.setattr(run_manager, "_paths", lambda: paths)
    monkeypatch.setattr(run_manager, "validate_run_config", lambda *_: None)
    monkeypatch.setattr(run_manager, "load_model_registry", lambda _: FakeRegistry())
    release = Event()
    evaluated = []

    def evaluator(**kwargs):
        evaluated.append(kwargs["modulations"])
        kwargs["progress_callback"](
            {
                "event": "combination_started",
                "benchmark": "gsm8k",
                "modulation": kwargs["modulations"][0],
                "model": "model",
                "total": 1,
                "run_id": len(evaluated),
            }
        )
        assert release.wait(timeout=2)

    chain = create_run_chain(paths.database_path, name="study")
    chain = update_run_chain(
        paths.database_path,
        chain["id"],
        steps=[
            {"label": "tone", "config": {**CONFIG, "modulations": ["rude"]}},
            {"label": "plain", "config": {**CONFIG, "modulations": ["plain"]}},
        ],
    )
    manager = run_manager.RunManager(evaluator=evaluator)
    steps = [(step["id"], RunConfig(**step["config"])) for step in chain["steps"]]

    def step_states():
        stored = get_run_chain(paths.database_path, chain["id"])
        return [step["job"]["state"] for step in stored["steps"]]

    manager.submit_chain(steps)
    _wait_for(lambda: step_states() == ["running", "queued"])

    with pytest.raises(ValueError, match="already queued or running"):
        manager.submit_chain(steps)

    release.set()
    _wait_for(lambda: step_states() == ["done", "done"])
    finished = get_run_chain(paths.database_path, chain["id"])
    assert evaluated == [["rude"], ["plain"]]
    assert [step["job"]["run_ids"] for step in finished["steps"]] == [[1], [2]]


def test_cancelled_jobs_leave_the_queue(tmp_path, monkeypatch):
    paths = _paths(tmp_path)
    monkeypatch.setattr(run_manager, "_paths", lambda: paths)
    monkeypatch.setattr(run_manager, "load_model_registry", lambda _: FakeRegistry())
    release = Event()
    manager = run_manager.RunManager(evaluator=lambda **_: release.wait(timeout=2))

    active = manager._enqueue(RunConfig(**CONFIG))
    waiting = manager._enqueue(RunConfig(**CONFIG))
    _wait_for(lambda: manager.status()["active"] is not None)

    with pytest.raises(ValueError, match="cannot be cancelled"):
        manager.cancel(active["job_id"])
    assert manager.cancel(waiting["job_id"]) == {
        "job_id": waiting["job_id"],
        "state": "cancelled",
    }
    assert manager.cancel("missing") is None
    assert manager.status()["queued"] == []
    assert list_run_jobs(paths.database_path, states=("cancelled",))[0]["job_id"] == (
        waiting["job_id"]
    )

    release.set()
    _wait_for(lambda: list_run_jobs(paths.database_path, states=("done",)))


def test_recover_requeues_waiting_jobs_and_fails_interrupted_ones(tmp_path):
    database_path = tmp_path / "results.db"
    stored = {
        "chain_step_id": None,
        "config": {**CONFIG, "max_samples": None},
        "submitted_at": "2026-11-11T10:00:00+01:00",
        "started_at": None,
        "finished_at": None,
        "message": None,
        "run_ids": [],
    }
    save_run_job(database_path, {**stored, "job_id": "interrupted", "state": "running"})
    save_run_job(database_path, {**stored, "job_id": "waiting", "state": "queued"})
    manager = run_manager.RunManager(evaluator=lambda **_: None)
    manager._worker_running = True  # keep recovered jobs in the queue for inspection

    manager.recover(database_path)

    assert [job["job_id"] for job in manager.status()["queued"]] == ["waiting"]
    interrupted = list_run_jobs(database_path, states=("error",))
    assert interrupted[0]["job_id"] == "interrupted"
    assert "interrupted by backend restart" in interrupted[0]["message"]


def test_chain_routes_create_edit_and_start(tmp_path, monkeypatch):
    monkeypatch.setenv("PRISM_DATABASE_PATH", str(tmp_path / "results.db"))
    monkeypatch.setattr("src.api.routes.validate_run", lambda _: None)
    submitted = []
    monkeypatch.setattr(
        "src.api.run_manager.RunManager.submit_chain",
        lambda self, steps: submitted.append(steps) or [],
    )

    with TestClient(app) as client:
        template = client.post(
            "/api/run-templates", json={"name": " tone ", "config": CONFIG}
        )
        chain = client.post("/api/run-chains", json={"name": "study"}).json()
        empty_start = client.post(f"/api/run-chains/{chain['id']}/start")
        updated = client.patch(
            f"/api/run-chains/{chain['id']}",
            json={"steps": [{"label": "tone", "config": template.json()["config"]}]},
        )
        started = client.post(f"/api/run-chains/{chain['id']}/start")
        chains = client.get("/api/run-chains").json()
        missing = client.patch("/api/run-chains/999", json={"name": "x"})

    assert template.status_code == 201
    assert template.json()["name"] == "tone"
    assert empty_start.status_code == 422
    assert updated.json()["steps"][0]["label"] == "tone"
    assert started.status_code == 202
    step_id, config = submitted[0][0]
    assert step_id == updated.json()["steps"][0]["id"]
    assert config.modulations == ["plain", "rude"]
    assert [chain["name"] for chain in chains] == ["study"]
    assert missing.status_code == 404


def test_template_route_rejects_invalid_runs(tmp_path, monkeypatch):
    monkeypatch.setenv("PRISM_DATABASE_PATH", str(tmp_path / "results.db"))

    def reject(_):
        raise ValueError("Unknown provider 'nope'.")

    monkeypatch.setattr("src.api.routes.validate_run", reject)

    with TestClient(app) as client:
        response = client.post(
            "/api/run-templates",
            json={"name": "broken", "config": {**CONFIG, "provider": "nope"}},
        )

    assert response.status_code == 422
    assert response.json()["detail"] == "Unknown provider 'nope'."


class FakeRegistry:
    def resolve_models(self, provider, names):
        return []
