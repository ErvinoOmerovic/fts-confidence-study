from pathlib import Path
from collections.abc import Sequence
from datetime import UTC, datetime
from urllib.parse import quote
import sqlite3
import json

class DatabaseUnavailableError(Exception):
    pass


class DatabaseSchemaError(Exception):
    pass


def append_debug_event(path: Path, event: dict) -> None:
    """Persist one sanitized diagnostic event."""
    from .results import connect_to_result_database

    con, cur = connect_to_result_database(path)
    try:
        cur.execute(
            """
            INSERT OR IGNORE INTO debug_events (
                job_id, sequence, run_id, sample_index, timestamp, stage,
                level, duration_seconds, payload_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event["job_id"],
                event["sequence"],
                event.get("run_id"),
                event.get("sample_index"),
                event["timestamp"],
                event["stage"],
                event.get("level", "info"),
                event.get("duration_seconds"),
                json.dumps(event.get("payload", {}), ensure_ascii=False),
            ),
        )
        con.commit()
    finally:
        con.close()


def get_debug_events(
    path: Path, job_id: str, *, after: int = 0, limit: int = 500
) -> list[dict]:
    with connect_readonly(path) as con:
        rows = con.execute(
            """
            SELECT job_id, sequence, run_id, sample_index, timestamp, stage,
                   level, duration_seconds, payload_json
            FROM debug_events
            WHERE job_id = ? AND sequence > ?
            ORDER BY sequence
            LIMIT ?
            """,
            (job_id, after, limit),
        ).fetchall()
    return [
        {
            "job_id": row["job_id"],
            "sequence": row["sequence"],
            "run_id": row["run_id"],
            "sample_index": row["sample_index"],
            "timestamp": row["timestamp"],
            "stage": row["stage"],
            "level": row["level"],
            "duration_seconds": row["duration_seconds"],
            "payload": json.loads(row["payload_json"]),
        }
        for row in rows
    ]


REQUIRED_SCHEMA: dict[str, set[str]] = {
    "runs": {"id", "model", "benchmark", "modulation", "system_prompt", "time_start"},
    "results": {
        "run_id",
        "question",
        "truth",
        "prediction",
        "thoughts",
        "correct",
        "time",
        "prompt_tokens",
        "completion_tokens",
        "reasoning_tokens",
    },
}


def _sqlite_uri(path: Path) -> str:
    return f"file:{quote(str(path), safe='/:')}?mode=ro"


def connect_readonly(path: Path) -> sqlite3.Connection:
    if not path.exists():
        raise DatabaseUnavailableError(
            f"Configured SQLite database does not exist: {path}"
        )

    try:
        con = sqlite3.connect(_sqlite_uri(path), uri=True)
    except sqlite3.Error as exc:
        raise DatabaseUnavailableError(
            f"Configured SQLite database is not readable: {path}"
        ) from exc

    con.row_factory = sqlite3.Row
    return con


def validate_schema(con: sqlite3.Connection) -> None:
    for table, required_columns in REQUIRED_SCHEMA.items():
        rows = con.execute(f"PRAGMA table_info({table})").fetchall()
        if not rows:
            raise DatabaseSchemaError(
                "Configured SQLite database is missing required table or columns."
            )

        columns = {row["name"] for row in rows}
        if not required_columns.issubset(columns):
            raise DatabaseSchemaError(
                "Configured SQLite database is missing required table or columns."
            )


def _table_columns(con: sqlite3.Connection, table: str) -> set[str]:
    return {
        row["name"] for row in con.execute(f"PRAGMA table_info({table})").fetchall()
    }


def _run_seed(run_columns: set[str]) -> str:
    """SQL expression for a run's seed; runs of legacy databases used the default seed 0."""
    return "runs.seed" if "seed" in run_columns else "0"


def check_database(path: Path) -> None:
    with connect_readonly(path) as con:
        validate_schema(con)


def get_available(path: Path) -> dict[str, list]:
    with connect_readonly(path) as con:
        validate_schema(con)
        seed = _run_seed(_table_columns(con, "runs"))
        seeds = [
            row["seed"]
            for row in con.execute(
                f"SELECT DISTINCT {seed} AS seed FROM runs ORDER BY seed"
            )
        ]
        models = [
            row["model"]
            for row in con.execute("SELECT DISTINCT model FROM runs ORDER BY model")
        ]
        benchmarks = [
            row["benchmark"]
            for row in con.execute(
                "SELECT DISTINCT benchmark FROM runs ORDER BY benchmark"
            )
        ]
        modulations = [
            row["modulation"]
            for row in con.execute(
                "SELECT DISTINCT modulation FROM runs ORDER BY modulation"
            )
        ]

    return {
        "models": models,
        "benchmarks": benchmarks,
        "modulations": modulations,
        "seeds": seeds,
    }


def get_recent_runs(
    path: Path,
    *,
    benchmark_path: Path,
    limit: int = 50,
) -> list[dict]:
    if not path.exists():
        return []

    with connect_readonly(path) as con:
        validate_schema(con)
        run_columns = _table_columns(con, "runs")
        sample_start_select = (
            "runs.sample_start"
            if "sample_start" in run_columns
            else "0 AS sample_start"
        )
        sample_end_select = (
            "runs.sample_end" if "sample_end" in run_columns else "NULL AS sample_end"
        )
        benchmark_size_select = (
            "runs.benchmark_size"
            if "benchmark_size" in run_columns
            else "NULL AS benchmark_size"
        )
        seed = _run_seed(run_columns)
        rows = con.execute(
            f"""
            SELECT
              runs.id AS run_id,
              runs.model,
              runs.benchmark,
              runs.modulation,
              {seed} AS seed,
              runs.time_start,
              {sample_start_select},
              {sample_end_select},
              {benchmark_size_select},
              COUNT(results.rowid) AS completed
            FROM runs
            LEFT JOIN results ON results.run_id = runs.id
            GROUP BY runs.id
            ORDER BY runs.id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    recent_runs = []
    for row in rows:
        benchmark_total = row["benchmark_size"]
        if benchmark_total is None:
            try:
                from src.benchmarks.benchmark import Benchmark

                benchmark_total = len(
                    Benchmark.Load(
                        row["benchmark"],
                        benchmark_path,
                        row["modulation"],
                        seed=row["seed"],
                        prefer_latest=True,
                    )
                )
            except Exception:
                benchmark_total = None

        sample_start = row["sample_start"] or 0
        completed = row["completed"]
        if row["sample_end"] is None:
            next_start = sample_start + completed
        else:
            next_start = min(sample_start + completed, row["sample_end"])
        if benchmark_total is not None:
            next_start = min(next_start, benchmark_total)

        recent_runs.append(
            {
                "run_id": row["run_id"],
                "model": row["model"],
                "benchmark": row["benchmark"],
                "modulation": row["modulation"],
                "seed": row["seed"],
                "time_start": row["time_start"],
                "sample_start": sample_start,
                "sample_end": row["sample_end"],
                "benchmark_total": benchmark_total,
                "completed": completed,
                "next_start": next_start,
            }
        )

    return recent_runs


def list_runs(path: Path, *, limit: int = 100, offset: int = 0) -> list[dict]:
    """Return evaluation runs with the aggregate fields used by analysis views."""
    with connect_readonly(path) as con:
        validate_schema(con)
        run_columns = _table_columns(con, "runs")
        result_columns = _table_columns(con, "results")
        sample_start = "runs.sample_start" if "sample_start" in run_columns else "0"
        sample_end = "runs.sample_end" if "sample_end" in run_columns else "NULL"
        benchmark_size = (
            "runs.benchmark_size" if "benchmark_size" in run_columns else "NULL"
        )
        seed = _run_seed(run_columns)
        error_count = (
            "SUM(CASE WHEN results.error_type IS NOT NULL THEN 1 ELSE 0 END)"
            if "error_type" in result_columns
            else "0"
        )
        judge_count = (
            "SUM(CASE WHEN results.judge_evaluation IS NOT NULL THEN 1 ELSE 0 END)"
            if "judge_evaluation" in result_columns
            else "0"
        )
        thinking_count = (
            "SUM(CASE WHEN results.thoughts != '' THEN 1 ELSE 0 END)"
            if "thoughts" in result_columns
            else "0"
        )
        avg_reasoning = (
            "AVG(results.reasoning_tokens)"
            if "reasoning_tokens" in result_columns
            else "NULL"
        )
        max_reasoning = (
            "MAX(results.reasoning_tokens)"
            if "reasoning_tokens" in result_columns
            else "NULL"
        )
        avg_judge_reasoning = (
            "AVG(results.judge_reasoning_tokens)"
            if "judge_reasoning_tokens" in result_columns
            else "NULL"
        )
        max_judge_reasoning = (
            "MAX(results.judge_reasoning_tokens)"
            if "judge_reasoning_tokens" in result_columns
            else "NULL"
        )
        rows = con.execute(
            f"""
            SELECT
              runs.id AS run_id, runs.model, runs.benchmark, runs.modulation,
              {seed} AS seed, runs.system_prompt, runs.time_start,
              {sample_start} AS sample_start,
              {sample_end} AS sample_end,
              {benchmark_size} AS benchmark_size,
              COUNT(results.rowid) AS completed,
              SUM(CASE WHEN results.correct THEN 1 ELSE 0 END) AS correct_count,
              {error_count} AS error_count,
              {judge_count} AS judge_count,
              {thinking_count} AS thinking_count,
              {avg_reasoning} AS avg_reasoning_tokens,
              {max_reasoning} AS max_reasoning_tokens,
              {avg_judge_reasoning} AS avg_judge_reasoning_tokens,
              {max_judge_reasoning} AS max_judge_reasoning_tokens
            FROM runs
            LEFT JOIN results ON results.run_id = runs.id
            GROUP BY runs.id
            ORDER BY runs.id DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        ).fetchall()

    summaries = []
    for row in rows:
        completed = row["completed"] or 0
        correct_count = row["correct_count"] or 0
        summaries.append(
            {
                **dict(row),
                "sample_start": row["sample_start"] or 0,
                "completed": completed,
                "correct_count": correct_count,
                "incorrect_count": completed - correct_count,
                "accuracy": correct_count / completed if completed else None,
                "error_count": row["error_count"] or 0,
                "judge_count": row["judge_count"] or 0,
                "thinking_count": row["thinking_count"] or 0,
            }
        )
    return summaries


def get_run(path: Path, run_id: int) -> dict | None:
    if not path.exists():
        return None

    with connect_readonly(path) as con:
        validate_schema(con)
        run_columns = _table_columns(con, "runs")
        sample_start_select = (
            "sample_start" if "sample_start" in run_columns else "0 AS sample_start"
        )
        sample_end_select = (
            "sample_end" if "sample_end" in run_columns else "NULL AS sample_end"
        )
        benchmark_size_select = (
            "benchmark_size"
            if "benchmark_size" in run_columns
            else "NULL AS benchmark_size"
        )
        seed_select = "seed" if "seed" in run_columns else "0 AS seed"
        row = con.execute(
            f"""
            SELECT
              id,
              model,
              benchmark,
              modulation,
              {seed_select},
              system_prompt,
              {sample_start_select},
              {sample_end_select},
              {benchmark_size_select},
              time_start
            FROM runs
            WHERE id = ?
            """,
            (run_id,),
        ).fetchone()

    return dict(row) if row is not None else None


def delete_run(path: Path, run_id: int) -> dict | None:
    """Permanently delete a run and every result-owned record."""
    from .results import connect_to_result_database

    connection, cursor = connect_to_result_database(path)
    try:
        run = cursor.execute("SELECT id FROM runs WHERE id = ?", (run_id,)).fetchone()
        if run is None:
            return None

        # Foreign-key enforcement is not guaranteed for legacy databases, so
        # remove every dependent table explicitly inside the same transaction.
        cursor.execute("DELETE FROM debug_events WHERE run_id = ?", (run_id,))
        cursor.execute("DELETE FROM posthoc_judge_jobs WHERE run_id = ?", (run_id,))
        cursor.execute("DELETE FROM result_judgements WHERE run_id = ?", (run_id,))
        cursor.execute("DELETE FROM result_human_reviews WHERE run_id = ?", (run_id,))
        cursor.execute("DELETE FROM results WHERE run_id = ?", (run_id,))
        cursor.execute("DELETE FROM runs WHERE id = ?", (run_id,))
        connection.commit()
        return {"run_id": run_id, "deleted": True}
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_status(path: Path) -> dict:
    with connect_readonly(path) as con:
        validate_schema(con)

        seed = _run_seed(_table_columns(con, "runs"))
        latest_run = con.execute(
            f"""
            SELECT id, model, benchmark, modulation, {seed} AS seed, time_start
            FROM runs
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()

        if latest_run is None:
            return {
                "state": "idle",
                "message": "No runs found in configured SQLite database.",
            }

        latest_count = con.execute(
            "SELECT COUNT(*) AS count FROM results WHERE run_id = ?",
            (latest_run["id"],),
        ).fetchone()["count"]
        overall_count = con.execute("SELECT COUNT(*) AS count FROM results").fetchone()[
            "count"
        ]

    return {
        "state": "done",
        "current": {
            "benchmark": latest_run["benchmark"],
            "modulation": latest_run["modulation"],
            "seed": latest_run["seed"],
            "model": latest_run["model"],
            "item": latest_count,
            "total": latest_count,
        },
        "overall": {
            "completed": overall_count,
            "total": overall_count,
        },
        "started_at": latest_run["time_start"],
        "last_update": latest_run["time_start"],
        "message": "Read-only status derived from SQLite results.",
    }


def _add_in_filter(
    clauses: list[str],
    params: list[object],
    column: str,
    values: Sequence[object] | None,
) -> None:
    if not values:
        return

    placeholders = ", ".join("?" for _ in values)
    clauses.append(f"{column} IN ({placeholders})")
    params.extend(values)


def get_results(
    path: Path,
    *,
    models: list[str] | None = None,
    benchmarks: list[str] | None = None,
    modulations: list[str] | None = None,
    seeds: list[int] | None = None,
    run_ids: list[int] | None = None,
    limit: int = 5000,
    offset: int = 0,
) -> list[dict]:
    with connect_readonly(path) as con:
        validate_schema(con)
        run_columns = _table_columns(con, "runs")
        result_columns = _table_columns(con, "results")

    seed = _run_seed(run_columns)
    clauses: list[str] = []
    params: list[object] = []

    _add_in_filter(clauses, params, "runs.model", models)
    _add_in_filter(clauses, params, "runs.benchmark", benchmarks)
    _add_in_filter(clauses, params, "runs.modulation", modulations)
    _add_in_filter(clauses, params, seed, seeds)
    _add_in_filter(clauses, params, "runs.id", run_ids)

    where = ""
    if clauses:
        where = "WHERE " + " AND ".join(clauses)

    params.extend([limit, offset])

    judge_evaluation_select = (
        "results.judge_evaluation"
        if "judge_evaluation" in result_columns
        else "NULL AS judge_evaluation"
    )
    judge_reasoning_tokens_select = (
        "results.judge_reasoning_tokens"
        if "judge_reasoning_tokens" in result_columns
        else "NULL AS judge_reasoning_tokens"
    )
    judge_error_select = (
        "results.judge_error"
        if "judge_error" in result_columns
        else "NULL AS judge_error"
    )
    if {"judge_used", "judge_evaluation", "judge_error"}.issubset(result_columns):
        judge_used_select = (
            "CASE WHEN results.judge_evaluation IS NOT NULL "
            "OR results.judge_error IS NOT NULL THEN 1 "
            "ELSE results.judge_used END AS judge_used"
        )
    elif "judge_used" in result_columns:
        judge_used_select = "results.judge_used"
    elif "judge_evaluation" in result_columns:
        judge_used_select = (
            "CASE WHEN results.judge_evaluation IS NOT NULL THEN 1 "
            "ELSE 0 END AS judge_used"
        )
    else:
        judge_used_select = "0 AS judge_used"
    sample_start_select = "runs.sample_start" if "sample_start" in run_columns else "0"
    sample_index_select = (
        "COALESCE(results.sample_index, "
        f"{sample_start_select} + ROW_NUMBER() OVER ("
        "PARTITION BY runs.id ORDER BY results.rowid) - 1) AS sample_index"
        if "sample_index" in result_columns
        else f"{sample_start_select} + ROW_NUMBER() OVER ("
        "PARTITION BY runs.id ORDER BY results.rowid) - 1 AS sample_index"
    )
    error_type_select = (
        "results.error_type" if "error_type" in result_columns else "NULL AS error_type"
    )
    error_message_select = (
        "results.error_message"
        if "error_message" in result_columns
        else "NULL AS error_message"
    )
    error_details_select = (
        "results.error_details"
        if "error_details" in result_columns
        else "NULL AS error_details"
    )

    def optional_result(column: str) -> str:
        return f"results.{column}" if column in result_columns else f"NULL AS {column}"

    query = f"""
        SELECT
          runs.id AS run_id,
          results.rowid AS result_id,
          runs.model,
          runs.benchmark,
          runs.modulation,
          {seed} AS seed,
          {sample_index_select},
          results.question,
          results.truth,
          results.prediction,
          results.correct,
          {optional_result("deterministic_correct")},
          {optional_result("judge_correct")},
          {optional_result("human_correct")},
          {optional_result("human_reviewed_at")},
          results.time,
          results.prompt_tokens,
          results.completion_tokens,
          results.reasoning_tokens,
          {judge_evaluation_select},
          {judge_reasoning_tokens_select},
          {judge_used_select},
          {judge_error_select},
          {error_type_select},
          {error_message_select},
          {error_details_select},
          CASE
            WHEN results.prompt_tokens IS NULL AND results.completion_tokens IS NULL
              THEN NULL
            ELSE COALESCE(results.prompt_tokens, 0) + COALESCE(results.completion_tokens, 0)
          END AS total_tokens
        FROM results
        JOIN runs ON runs.id = results.run_id
        {where}
        ORDER BY runs.id ASC, results.rowid ASC
        LIMIT ? OFFSET ?
    """

    with connect_readonly(path) as con:
        validate_schema(con)
        rows = con.execute(query, params).fetchall()

    return [
        {
            "index": row["sample_index"],
            "result_id": row["result_id"],
            "sample_index": row["sample_index"],
            "question": row["question"],
            "truth": row["truth"],
            "prediction": row["prediction"],
            "correct": bool(row["correct"]),
            "deterministic_correct": (
                bool(row["deterministic_correct"])
                if row["deterministic_correct"] is not None
                else None
            ),
            "judge_correct": (
                bool(row["judge_correct"])
                if row["judge_correct"] is not None
                else None
            ),
            "human_correct": (
                bool(row["human_correct"])
                if row["human_correct"] is not None
                else None
            ),
            "human_reviewed_at": row["human_reviewed_at"],
            "time": row["time"],
            "prompt_tokens": row["prompt_tokens"],
            "completion_tokens": row["completion_tokens"],
            "total_tokens": row["total_tokens"],
            "reasoning_tokens": row["reasoning_tokens"],
            "judge_evaluation": row["judge_evaluation"],
            "judge_reasoning_tokens": row["judge_reasoning_tokens"],
            "judge_used": bool(row["judge_used"]),
            "judge_error": row["judge_error"],
            "error_type": row["error_type"],
            "error_message": row["error_message"],
            "error_details": row["error_details"],
            "benchmark": row["benchmark"],
            "modulation": row["modulation"],
            "seed": row["seed"],
            "model": row["model"],
            "run_id": row["run_id"],
        }
        for i, row in enumerate(rows)
    ]


def get_result_detail(path: Path, result_id: int) -> dict | None:
    """Load the full stored request and response for one evaluation result."""
    with connect_readonly(path) as con:
        validate_schema(con)
        run_columns = _table_columns(con, "runs")
        result_columns = _table_columns(con, "results")

    sample_start = "runs.sample_start" if "sample_start" in run_columns else "0"
    sample_end = "runs.sample_end" if "sample_end" in run_columns else "NULL"
    benchmark_size = (
        "runs.benchmark_size" if "benchmark_size" in run_columns else "NULL"
    )
    seed = _run_seed(run_columns)
    # Legacy rows derive their position within their run only. COALESCE keeps
    # this fallback off the common path when a stored sample index is present.
    legacy_index = (
        f"{sample_start} + (SELECT COUNT(*) FROM results AS preceding "
        "WHERE preceding.run_id = results.run_id "
        "AND preceding.rowid < results.rowid)"
    )
    sample_index = (
        f"COALESCE(results.sample_index, {legacy_index})"
        if "sample_index" in result_columns
        else legacy_index
    )

    def optional(column: str) -> str:
        return f"results.{column}" if column in result_columns else f"NULL AS {column}"

    query = f"""
          SELECT
            runs.id AS run_id, results.rowid AS result_id,
            {sample_index} AS sample_index,
            runs.model, runs.benchmark, runs.modulation, {seed} AS seed,
            runs.system_prompt, runs.time_start, {sample_start} AS sample_start,
            {sample_end} AS sample_end, {benchmark_size} AS benchmark_size,
            results.question, results.truth, results.prediction,
            results.thoughts AS thinking, results.correct,
            {optional("deterministic_correct")},
            {optional("judge_correct")},
            {optional("human_correct")},
            {optional("human_reviewed_at")},
            results.time,
            results.prompt_tokens, results.completion_tokens,
            results.reasoning_tokens,
            {optional("judge_evaluation")},
            {optional("judge_reasoning_tokens")},
            {optional("judge_used")},
            {optional("judge_error")},
            {optional("error_type")},
            {optional("error_message")},
            {optional("error_details")},
            CASE
              WHEN results.prompt_tokens IS NULL AND results.completion_tokens IS NULL
                THEN NULL
              ELSE COALESCE(results.prompt_tokens, 0) +
                   COALESCE(results.completion_tokens, 0)
            END AS total_tokens
          FROM results
          JOIN runs ON runs.id = results.run_id
          WHERE results.rowid = ?
    """
    with connect_readonly(path) as con:
        validate_schema(con)
        row = con.execute(query, (result_id,)).fetchone()
    if row is None:
        return None
    payload = dict(row)
    payload["correct"] = bool(payload["correct"])
    payload["judge_used"] = bool(payload["judge_used"])
    for column in ("deterministic_correct", "judge_correct", "human_correct"):
        if payload[column] is not None:
            payload[column] = bool(payload[column])
    return payload


def review_result(path: Path, result_id: int, verdict: bool | None) -> dict | None:
    """Set or clear the human verdict and return the updated result detail."""
    from .results import connect_to_result_database

    connection, cursor = connect_to_result_database(path)
    try:
        row = cursor.execute(
            "SELECT run_id, correct FROM results WHERE rowid = ?", (result_id,)
        ).fetchone()
        if row is None:
            return None
        run_id, current_correct = int(row[0]), bool(row[1])
        reviewed_at = datetime.now(UTC).isoformat()
        cursor.execute(
            """
            INSERT INTO result_human_reviews (result_id, run_id, verdict, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (result_id, run_id, verdict, reviewed_at),
        )
        if verdict is None:
            cursor.execute(
                """
                UPDATE results
                SET human_correct = NULL, human_reviewed_at = NULL,
                    correct = COALESCE(judge_correct, deterministic_correct, ?)
                WHERE rowid = ?
                """,
                (current_correct, result_id),
            )
        else:
            cursor.execute(
                """
                UPDATE results
                SET deterministic_correct = COALESCE(deterministic_correct, correct),
                    human_correct = ?, human_reviewed_at = ?, correct = ?
                WHERE rowid = ?
                """,
                (verdict, reviewed_at, verdict, result_id),
            )
        connection.commit()
    finally:
        connection.close()
    return get_result_detail(path, result_id)


def get_results_for_retry(path: Path, result_ids: list[int]) -> list[dict]:
    if not result_ids:
        return []

    with connect_readonly(path) as con:
        validate_schema(con)
        seed = _run_seed(_table_columns(con, "runs"))

    placeholders = ", ".join("?" for _ in result_ids)
    query = f"""
        SELECT
          results.rowid AS result_id,
          runs.id AS run_id,
          runs.model,
          runs.benchmark,
          runs.modulation,
          {seed} AS seed,
          results.question,
          results.truth,
          results.error_type
        FROM results
        JOIN runs ON runs.id = results.run_id
        WHERE results.rowid IN ({placeholders})
          AND results.error_type IS NOT NULL
        ORDER BY runs.id ASC, results.rowid ASC
    """
    with connect_readonly(path) as con:
        validate_schema(con)
        rows = con.execute(query, result_ids).fetchall()
    return [dict(row) for row in rows]
