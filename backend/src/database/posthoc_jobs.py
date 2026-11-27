"""Durable storage for post-hoc judge jobs."""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import sqlite3

from .results import connect_to_result_database
from .results_repository import connect_readonly


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def upsert_posthoc_job(cursor: sqlite3.Cursor, payload: dict) -> None:
    cursor.execute(
        """
        INSERT INTO posthoc_judge_jobs (
            job_id, run_id, state, payload_json, updated_at
        ) VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(job_id) DO UPDATE SET
            state = excluded.state,
            payload_json = excluded.payload_json,
            updated_at = excluded.updated_at
        """,
        (
            payload["job_id"],
            payload["run_id"],
            payload["state"],
            json.dumps(payload, sort_keys=True),
            _now(),
        ),
    )


def save_posthoc_job(path: Path, payload: dict) -> None:
    connection, cursor = connect_to_result_database(path)
    try:
        upsert_posthoc_job(cursor, payload)
        connection.commit()
    finally:
        connection.close()


def load_posthoc_job(path: Path, job_id: str) -> dict | None:
    with connect_readonly(path) as connection:
        row = connection.execute(
            "SELECT payload_json FROM posthoc_judge_jobs WHERE job_id = ?", (job_id,)
        ).fetchone()
    return json.loads(row["payload_json"]) if row is not None else None


def list_posthoc_jobs(path: Path, *, limit: int = 100) -> list[dict]:
    with connect_readonly(path) as connection:
        rows = connection.execute(
            """
            SELECT payload_json FROM posthoc_judge_jobs
            ORDER BY updated_at DESC, rowid DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [json.loads(row["payload_json"]) for row in rows]
