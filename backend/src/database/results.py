"""SQLite initialization for evaluation result databases."""

import sqlite3
from collections.abc import Callable
from pathlib import Path

from src.database_migrations import migrate_result_database


def connect_to_result_database(
    path: str | Path, row_factory: Callable | None = None
) -> tuple[sqlite3.Connection, sqlite3.Cursor]:
    """Open a results database, creating and migrating its schema as needed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)

    if row_factory is not None:
        connection.row_factory = row_factory
    cursor = connection.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS runs (
            id INTEGER PRIMARY KEY NOT NULL,
            model TEXT NOT NULL,
            benchmark TEXT NOT NULL,
            modulation TEXT NOT NULL,
            seed INTEGER NOT NULL DEFAULT 0,
            system_prompt TEXT NOT NULL,
            sample_start INTEGER NOT NULL DEFAULT 0,
            sample_end INTEGER,
            benchmark_size INTEGER,
            time_start TEXT
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS results (
            run_id REFERENCES runs(id),
            sample_index INTEGER,
            question TEXT NOT NULL,
            truth TEXT NOT NULL,
            prediction TEXT NOT NULL,
            thoughts TEXT NOT NULL,
            correct INTEGER NOT NULL,
            deterministic_correct INTEGER,
            judge_correct INTEGER,
            human_correct INTEGER,
            human_reviewed_at TEXT,
            time FLOAT,
            prompt_tokens INTEGER,
            completion_tokens INTEGER,
            reasoning_tokens INTEGER,
            judge_evaluation TEXT,
            judge_reasoning_tokens INTEGER,
            judge_used INTEGER NOT NULL DEFAULT 0,
            judge_error TEXT,
            error_type TEXT,
            error_message TEXT,
            error_details TEXT
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS result_judgements (
            id INTEGER PRIMARY KEY NOT NULL,
            result_id INTEGER NOT NULL,
            run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
            judge_name TEXT NOT NULL,
            provider TEXT NOT NULL,
            model TEXT NOT NULL,
            system_prompt TEXT NOT NULL,
            request_options TEXT NOT NULL,
            configuration_hash TEXT NOT NULL,
            verdict INTEGER,
            evaluation TEXT,
            reasoning_tokens INTEGER,
            error TEXT,
            created_at TEXT NOT NULL,
            UNIQUE(result_id, configuration_hash)
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS result_human_reviews (
            id INTEGER PRIMARY KEY NOT NULL,
            result_id INTEGER NOT NULL,
            run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
            verdict INTEGER,
            created_at TEXT NOT NULL
        )
        """
    )
    cursor.execute(
        """
        CREATE TRIGGER IF NOT EXISTS result_judgements_require_result
        BEFORE INSERT ON result_judgements
        WHEN NOT EXISTS (
            SELECT 1 FROM results
            WHERE rowid = NEW.result_id AND run_id = NEW.run_id
        )
        BEGIN
            SELECT RAISE(ABORT, 'result judgement references a missing result');
        END
        """
    )
    cursor.execute(
        """
        CREATE TRIGGER IF NOT EXISTS results_delete_judgements
        AFTER DELETE ON results
        BEGIN
            DELETE FROM result_judgements WHERE result_id = OLD.rowid;
            DELETE FROM result_human_reviews WHERE result_id = OLD.rowid;
        END
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS posthoc_judge_jobs (
            job_id TEXT PRIMARY KEY NOT NULL,
            run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
            state TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS run_jobs (
            job_id TEXT PRIMARY KEY NOT NULL,
            chain_step_id INTEGER,
            state TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS run_templates (
            id INTEGER PRIMARY KEY NOT NULL,
            name TEXT NOT NULL UNIQUE,
            config_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS run_chains (
            id INTEGER PRIMARY KEY NOT NULL,
            name TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS run_chain_steps (
            id INTEGER PRIMARY KEY NOT NULL,
            chain_id INTEGER NOT NULL REFERENCES run_chains(id) ON DELETE CASCADE,
            position INTEGER NOT NULL,
            label TEXT NOT NULL,
            config_json TEXT NOT NULL
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS debug_events (
            id INTEGER PRIMARY KEY NOT NULL,
            job_id TEXT NOT NULL,
            sequence INTEGER NOT NULL,
            run_id INTEGER,
            sample_index INTEGER,
            timestamp TEXT NOT NULL,
            stage TEXT NOT NULL,
            level TEXT NOT NULL DEFAULT 'info',
            duration_seconds FLOAT,
            payload_json TEXT NOT NULL DEFAULT '{}',
            UNIQUE(job_id, sequence)
        )
        """
    )
    migrate_result_database(cursor)
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS debug_events_job_sequence "
        "ON debug_events(job_id, sequence)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS result_judgements_run_result "
        "ON result_judgements(run_id, result_id)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS result_human_reviews_run_result "
        "ON result_human_reviews(run_id, result_id, id)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS run_jobs_chain_step ON run_jobs(chain_step_id)"
    )
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS run_chain_steps_chain "
        "ON run_chain_steps(chain_id, position)"
    )
    cursor.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS posthoc_judge_jobs_active_run "
        "ON posthoc_judge_jobs(run_id) "
        "WHERE state IN ('queued', 'running')"
    )
    connection.commit()
    return connection, cursor


def connect_to_database(
    path: str | Path, row_factory: Callable | None = None
) -> tuple[sqlite3.Connection, sqlite3.Cursor]:
    """Backward-compatible name for :func:`connect_to_result_database`."""
    return connect_to_result_database(path, row_factory)
