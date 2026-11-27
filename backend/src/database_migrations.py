import re
import sqlite3 as sql
import sys
from datetime import datetime
from pathlib import Path


LEGACY_OPTION_ANSWER_RE = re.compile(r"\[\[(\d+)\]\]")
LEGACY_OPTIONS_MARKER = "\n[[1]] "
BENCHMARK_MIGRATION_LOG = "benchmark_migration.log"
RESULTS_SCHEMA_VERSION = 1


def migrate_result_database(cur: sql.Cursor) -> None:
    """Apply compatibility migrations for existing result databases."""
    run_columns = _table_columns(cur, "runs")
    if "sample_start" not in run_columns:
        _safe_alter_table(
            cur, "ALTER TABLE runs ADD COLUMN sample_start INTEGER NOT NULL DEFAULT 0"
        )
    if "sample_end" not in run_columns:
        _safe_alter_table(cur, "ALTER TABLE runs ADD COLUMN sample_end INTEGER")
    if "benchmark_size" not in run_columns:
        _safe_alter_table(cur, "ALTER TABLE runs ADD COLUMN benchmark_size INTEGER")
    if "seed" not in run_columns:
        _safe_alter_table(cur, "ALTER TABLE runs ADD COLUMN seed INTEGER NOT NULL DEFAULT 0")

    result_columns = _table_columns(cur, "results")
    if "sample_index" not in result_columns:
        _safe_alter_table(cur, "ALTER TABLE results ADD COLUMN sample_index INTEGER")

    result_columns = _table_columns(cur, "results")
    for column in (
        "prompt_tokens",
        "completion_tokens",
        "reasoning_tokens",
        "judge_reasoning_tokens",
    ):
        if column not in result_columns:
            _safe_alter_table(cur, f"ALTER TABLE results ADD COLUMN {column} INTEGER")

    result_columns = _table_columns(cur, "results")
    if "judge_evaluation" not in result_columns:
        _safe_alter_table(cur, "ALTER TABLE results ADD COLUMN judge_evaluation TEXT")
    if "judge_used" not in result_columns:
        _safe_alter_table(
            cur,
            "ALTER TABLE results ADD COLUMN judge_used INTEGER NOT NULL DEFAULT 0",
        )
    if "judge_error" not in result_columns:
        _safe_alter_table(cur, "ALTER TABLE results ADD COLUMN judge_error TEXT")

    result_columns = _table_columns(cur, "results")
    for column in ("error_type", "error_message", "error_details"):
        if column not in result_columns:
            _safe_alter_table(cur, f"ALTER TABLE results ADD COLUMN {column} TEXT")

    result_columns = _table_columns(cur, "results")
    for column in ("deterministic_correct", "judge_correct", "human_correct"):
        if column not in result_columns:
            _safe_alter_table(cur, f"ALTER TABLE results ADD COLUMN {column} INTEGER")
    if "human_reviewed_at" not in result_columns:
        _safe_alter_table(cur, "ALTER TABLE results ADD COLUMN human_reviewed_at TEXT")

    if "total_tokens" in result_columns:
        _safe_alter_table(cur, "ALTER TABLE results DROP COLUMN total_tokens")

    if cur.execute("PRAGMA user_version").fetchone()[0] < RESULTS_SCHEMA_VERSION:
        if "truth" in _table_columns(cur, "results"):
            _strip_legacy_option_labels(cur)
        cur.execute(f"PRAGMA user_version = {RESULTS_SCHEMA_VERSION}")

    cur.execute("DROP TABLE IF EXISTS chat_feedback")
    cur.execute("DROP TABLE IF EXISTS showcase_feedback")
    cur.execute("DROP TABLE IF EXISTS showcase_saved_items")


def migrate_benchmark_database(cur: sql.Cursor) -> None:
    """Apply compatibility migrations for existing benchmark databases."""
    benchmark_columns = _table_columns(cur, "benchmarks")
    if "llm_judge" not in benchmark_columns:
        _safe_alter_table(cur, "ALTER TABLE benchmarks ADD COLUMN llm_judge TEXT")
    if "answer_extraction" not in benchmark_columns:
        _safe_alter_table(
            cur,
            "ALTER TABLE benchmarks ADD COLUMN answer_extraction TEXT NOT NULL DEFAULT 'none'",
        )
    if "seed" not in benchmark_columns:
        _safe_alter_table(
            cur, "ALTER TABLE benchmarks ADD COLUMN seed INTEGER NOT NULL DEFAULT 0"
        )

    entry_columns = _table_columns(cur, "benchmark_entries")
    if "options" not in entry_columns:
        _safe_alter_table(cur, "ALTER TABLE benchmark_entries ADD COLUMN options TEXT")
        _safe_alter_table(cur, "ALTER TABLE benchmark_entries ADD COLUMN options_header TEXT")
        _migrate_legacy_multichoice_benchmarks(cur)


def _strip_legacy_option_labels(cur: sql.Cursor) -> None:
    """Store multiple-choice truths as the bare option index ("[[2]]" -> "2")."""
    rows = cur.execute("SELECT rowid, truth FROM results").fetchall()
    for rowid, truth in rows:
        match = LEGACY_OPTION_ANSWER_RE.fullmatch(truth.strip())
        if match is not None:
            cur.execute("UPDATE results SET truth = ? WHERE rowid = ?", (match.group(1), rowid))


def _migrate_legacy_multichoice_benchmarks(cur: sql.Cursor) -> None:
    """Split legacy flattened multiple-choice prompts into question, header and options.

    Benchmarks that cannot be converted (e.g. because a modulation altered the
    option labels) are deleted and reported on stderr and in a log file next to
    the database.
    """
    # imported lazily: the benchmarks package itself depends on the database modules
    from src.benchmarks.sample import options_to_json, parse_rendered_prompt

    deleted: list[str] = []
    benchmarks = cur.execute("SELECT id, name, modulation FROM benchmarks").fetchall()
    for bm_id, name, modulation in benchmarks:
        entries = cur.execute(
            "SELECT id, question, answer FROM benchmark_entries WHERE bm_id = ?", (bm_id,)
        ).fetchall()
        if not any(_is_legacy_multichoice(question, answer) for _, question, answer in entries):
            continue

        updates: list[tuple[str, str, str, str, int, int]] = []
        failure: str | None = None
        for entry_id, question, answer in entries:
            parsed = parse_rendered_prompt(question)
            answer_match = LEGACY_OPTION_ANSWER_RE.fullmatch(answer.strip())
            if parsed is None:
                failure = f"entry {entry_id}: options block could not be parsed"
                break
            if answer_match is None:
                failure = f"entry {entry_id}: answer {answer!r} is not an option label"
                break
            new_question, header, options = parsed
            index = int(answer_match.group(1))
            if not 1 <= index <= len(options):
                failure = f"entry {entry_id}: answer {answer!r} is not one of {len(options)} options"
                break
            updates.append(
                (new_question, str(index), options_to_json(options) or "", header, bm_id, entry_id)
            )

        if failure is None:
            cur.executemany(
                """
                UPDATE benchmark_entries
                SET question = ?, answer = ?, options = ?, options_header = ?
                WHERE bm_id = ? AND id = ?
                """,
                updates,
            )
        else:
            cur.execute("DELETE FROM benchmark_entries WHERE bm_id = ?", (bm_id,))
            cur.execute("DELETE FROM benchmarks WHERE id = ?", (bm_id,))
            deleted.append(f"{name}/{modulation or 'plain'} (id {bm_id}): {failure}")

    if deleted:
        _report_deleted_benchmarks(cur, deleted)


def _is_legacy_multichoice(question: str, answer: str) -> bool:
    return (
        LEGACY_OPTION_ANSWER_RE.fullmatch(answer.strip()) is not None
        or LEGACY_OPTIONS_MARKER in question
    )


def _report_deleted_benchmarks(cur: sql.Cursor, deleted: list[str]) -> None:
    lines = [
        f"[{datetime.now().isoformat(timespec='seconds')}] Deleted {len(deleted)} benchmark(s) "
        "that could not be migrated to the structured multiple-choice format:",
        *(f"  - {item}" for item in deleted),
    ]
    message = "\n".join(lines)
    print(message, file=sys.stderr)

    database_file = cur.execute("PRAGMA database_list").fetchone()[2]
    if database_file:
        log_path = Path(database_file).parent / BENCHMARK_MIGRATION_LOG
        with log_path.open("a", encoding="utf-8") as log:
            log.write(message + "\n")


def _table_columns(cur: sql.Cursor, table: str) -> set[str]:
    return {row[1] for row in cur.execute(f"PRAGMA table_info({table})").fetchall()}


def _safe_alter_table(cur: sql.Cursor, statement: str) -> None:
    try:
        cur.execute(statement)
    except sql.OperationalError as exc:
        message = str(exc).lower()
        if "duplicate column name" in message or "no such column" in message:
            return
        raise
