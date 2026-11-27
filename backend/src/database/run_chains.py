"""Ordered sequences of run configurations that execute one after another."""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import sqlite3

from .results import connect_to_result_database
from .results_repository import connect_readonly
from .run_jobs import latest_jobs_for_steps


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def list_run_chains(path: Path) -> list[dict]:
    with connect_readonly(path) as connection:
        chains = connection.execute(
            "SELECT id, name, created_at FROM run_chains ORDER BY created_at DESC, id DESC"
        ).fetchall()
        steps = connection.execute(
            "SELECT id, chain_id, position, label, config_json FROM run_chain_steps "
            "ORDER BY chain_id, position"
        ).fetchall()
    return _assemble(path, chains, steps)


def get_run_chain(path: Path, chain_id: int) -> dict | None:
    with connect_readonly(path) as connection:
        chains = connection.execute(
            "SELECT id, name, created_at FROM run_chains WHERE id = ?", (chain_id,)
        ).fetchall()
        steps = connection.execute(
            "SELECT id, chain_id, position, label, config_json FROM run_chain_steps "
            "WHERE chain_id = ? ORDER BY position",
            (chain_id,),
        ).fetchall()
    chains_with_steps = _assemble(path, chains, steps)
    return chains_with_steps[0] if chains_with_steps else None


def _assemble(
    path: Path, chains: list[sqlite3.Row], steps: list[sqlite3.Row]
) -> list[dict]:
    jobs = latest_jobs_for_steps(path, [step["id"] for step in steps])
    steps_by_chain: dict[int, list[dict]] = {}
    for step in steps:
        steps_by_chain.setdefault(step["chain_id"], []).append(
            {
                "id": step["id"],
                "position": step["position"],
                "label": step["label"],
                "config": json.loads(step["config_json"]),
                "job": jobs.get(step["id"]),
            }
        )
    return [
        {
            "id": chain["id"],
            "name": chain["name"],
            "created_at": chain["created_at"],
            "steps": steps_by_chain.get(chain["id"], []),
        }
        for chain in chains
    ]


def create_run_chain(path: Path, *, name: str) -> dict:
    connection, cursor = connect_to_result_database(path)
    try:
        cursor.execute(
            "INSERT INTO run_chains (name, created_at) VALUES (?, ?)", (name, _now())
        )
        chain_id = cursor.lastrowid
        connection.commit()
    finally:
        connection.close()
    assert chain_id is not None
    chain = get_run_chain(path, chain_id)
    assert chain is not None
    return chain


def update_run_chain(
    path: Path,
    chain_id: int,
    *,
    name: str | None = None,
    steps: list[dict] | None = None,
) -> dict | None:
    """Rename a chain and/or replace its steps, keeping ids of retained steps.

    Retained ids keep the link between a step and the jobs it already ran.
    """
    connection, cursor = connect_to_result_database(path)
    try:
        if cursor.execute(
            "SELECT 1 FROM run_chains WHERE id = ?", (chain_id,)
        ).fetchone() is None:
            return None
        if name is not None:
            cursor.execute(
                "UPDATE run_chains SET name = ? WHERE id = ?", (name, chain_id)
            )
        if steps is not None:
            _replace_steps(cursor, chain_id, steps)
        connection.commit()
    finally:
        connection.close()
    return get_run_chain(path, chain_id)


def _replace_steps(cursor: sqlite3.Cursor, chain_id: int, steps: list[dict]) -> None:
    existing = {
        row[0]
        for row in cursor.execute(
            "SELECT id FROM run_chain_steps WHERE chain_id = ?", (chain_id,)
        )
    }
    kept = {step["id"] for step in steps if step.get("id") is not None}
    unknown = kept - existing
    if unknown:
        raise ValueError(f"Step ids {sorted(unknown)} do not belong to this chain.")

    for step_id in existing - kept:
        cursor.execute("DELETE FROM run_chain_steps WHERE id = ?", (step_id,))
    for position, step in enumerate(steps, start=1):
        config_json = json.dumps(step["config"], sort_keys=True)
        if step.get("id") is None:
            cursor.execute(
                "INSERT INTO run_chain_steps (chain_id, position, label, config_json) "
                "VALUES (?, ?, ?, ?)",
                (chain_id, position, step["label"], config_json),
            )
        else:
            cursor.execute(
                "UPDATE run_chain_steps SET position = ?, label = ?, config_json = ? "
                "WHERE id = ?",
                (position, step["label"], config_json, step["id"]),
            )


def delete_run_chain(path: Path, chain_id: int) -> bool:
    connection, cursor = connect_to_result_database(path)
    try:
        cursor.execute("DELETE FROM run_chain_steps WHERE chain_id = ?", (chain_id,))
        cursor.execute("DELETE FROM run_chains WHERE id = ?", (chain_id,))
        connection.commit()
        return cursor.rowcount > 0
    finally:
        connection.close()
