"""Durable storage for evaluation jobs submitted through the API."""

from __future__ import annotations

from collections.abc import Collection
from datetime import datetime
import json
from pathlib import Path

from .results import connect_to_result_database
from .results_repository import connect_readonly


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def save_run_job(path: Path, payload: dict) -> None:
    connection, cursor = connect_to_result_database(path)
    try:
        cursor.execute(
            """
            INSERT INTO run_jobs (
                job_id, chain_step_id, state, payload_json, updated_at
            ) VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(job_id) DO UPDATE SET
                state = excluded.state,
                payload_json = excluded.payload_json,
                updated_at = excluded.updated_at
            """,
            (
                payload["job_id"],
                payload.get("chain_step_id"),
                payload["state"],
                json.dumps(payload, sort_keys=True),
                _now(),
            ),
        )
        connection.commit()
    finally:
        connection.close()


def list_run_jobs(path: Path, *, states: Collection[str]) -> list[dict]:
    """Return jobs in the given states in submission order."""
    placeholders = ", ".join("?" for _ in states)
    with connect_readonly(path) as connection:
        rows = connection.execute(
            f"SELECT payload_json FROM run_jobs WHERE state IN ({placeholders}) "
            "ORDER BY rowid",
            tuple(states),
        ).fetchall()
    return [json.loads(row["payload_json"]) for row in rows]


def latest_jobs_for_steps(path: Path, step_ids: Collection[int]) -> dict[int, dict]:
    """Map each chain step to the job most recently submitted for it."""
    if not step_ids:
        return {}
    placeholders = ", ".join("?" for _ in step_ids)
    with connect_readonly(path) as connection:
        rows = connection.execute(
            f"SELECT chain_step_id, payload_json FROM run_jobs "
            f"WHERE chain_step_id IN ({placeholders}) ORDER BY rowid",
            tuple(step_ids),
        ).fetchall()
    return {row["chain_step_id"]: json.loads(row["payload_json"]) for row in rows}
