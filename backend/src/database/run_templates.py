"""Saved run configurations that can be reused as runs or chain steps."""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import sqlite3

from .results import connect_to_result_database
from .results_repository import connect_readonly


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _template(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "config": json.loads(row["config_json"]),
        "created_at": row["created_at"],
    }


def list_run_templates(path: Path) -> list[dict]:
    with connect_readonly(path) as connection:
        rows = connection.execute(
            "SELECT id, name, config_json, created_at FROM run_templates ORDER BY name"
        ).fetchall()
    return [_template(row) for row in rows]


def create_run_template(path: Path, *, name: str, config: dict) -> dict:
    connection, cursor = connect_to_result_database(path, row_factory=sqlite3.Row)
    try:
        cursor.execute(
            "INSERT INTO run_templates (name, config_json, created_at) VALUES (?, ?, ?)",
            (name, json.dumps(config, sort_keys=True), _now()),
        )
        row = cursor.execute(
            "SELECT id, name, config_json, created_at FROM run_templates WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
        connection.commit()
    except sqlite3.IntegrityError as exc:
        raise ValueError(f"A template named '{name}' already exists.") from exc
    finally:
        connection.close()
    return _template(row)


def delete_run_template(path: Path, template_id: int) -> bool:
    connection, cursor = connect_to_result_database(path)
    try:
        cursor.execute("DELETE FROM run_templates WHERE id = ?", (template_id,))
        connection.commit()
        return cursor.rowcount > 0
    finally:
        connection.close()
