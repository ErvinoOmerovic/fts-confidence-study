import sqlite3

from fastapi.testclient import TestClient

from src.api.app import app
from src.database import connect_to_result_database


def test_api_startup_initializes_results_database(tmp_path, monkeypatch):
    database_path = tmp_path / "nested" / "results.db"
    monkeypatch.setenv("PRISM_DATABASE_PATH", str(database_path))

    assert not database_path.exists()

    with TestClient(app) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["ok"] is True

    with sqlite3.connect(database_path) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }

    assert {"runs", "results"}.issubset(tables)


def test_error_rerun_route_forwards_parallel_settings(tmp_path, monkeypatch):
    monkeypatch.setenv("PRISM_DATABASE_PATH", str(tmp_path / "results.db"))
    calls = []

    def fake_submit(self, **kwargs):
        calls.append(kwargs)
        return {"job_id": "job", "state": "queued", "queue_position": 1}

    monkeypatch.setattr(
        "src.api.run_manager.RunManager.submit_error_rerun",
        fake_submit,
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/runs/rerun-errors",
            json={
                "result_ids": [4, 9],
                "parallel": True,
                "parallel_workers": 3,
            },
        )

    assert response.status_code == 202
    assert calls == [
        {
            "result_ids": [4, 9],
            "provider": None,
            "parallel": True,
            "parallel_workers": 3,
        }
    ]


def test_delete_run_route_removes_run(tmp_path, monkeypatch):
    database_path = tmp_path / "results.db"
    monkeypatch.setenv("PRISM_DATABASE_PATH", str(database_path))
    connection, cursor = connect_to_result_database(database_path)
    cursor.execute(
        """
        INSERT INTO runs (model, benchmark, modulation, system_prompt, time_start)
        VALUES ('model', 'toy', 'plain', 'system', 'now')
        """
    )
    run_id = cursor.lastrowid
    cursor.execute(
        """
        INSERT INTO results (run_id, question, truth, prediction, thoughts, correct)
        VALUES (?, 'q', 'a', 'a', '', 1)
        """,
        (run_id,),
    )
    connection.commit()
    connection.close()

    with TestClient(app) as client:
        response = client.delete(f"/api/runs/{run_id}")

    assert response.status_code == 200
    assert response.json() == {"run_id": run_id, "deleted": True}

    connection = sqlite3.connect(database_path)
    assert connection.execute("SELECT COUNT(*) FROM runs").fetchone()[0] == 0
    assert connection.execute("SELECT COUNT(*) FROM results").fetchone()[0] == 0
    connection.close()


def test_modulation_definitions_lists_categories(tmp_path, monkeypatch):
    monkeypatch.setenv("PRISM_DATABASE_PATH", str(tmp_path / "results.db"))

    with TestClient(app) as client:
        response = client.get("/api/modulations/definitions")

    assert response.status_code == 200
    categories = {item["name"]: item["category"] for item in response.json()}
    assert categories["plain"] == "plain"
    assert categories["polite"] == "tone"
    assert categories["optionshuffle"] == "structure"
