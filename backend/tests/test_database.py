import sqlite3

import pytest

from src.database import (
    benchmark_database_path,
    connect_to_benchmark_database,
    connect_to_result_database,
)
from src.database.results_repository import delete_run, get_result_detail, get_results, list_runs


def test_result_database_initializes_required_tables(tmp_path):
    connection, cursor = connect_to_result_database(tmp_path / "results.db")

    tables = {
        row[0]
        for row in cursor.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    result_columns = {
        row[1] for row in cursor.execute("PRAGMA table_info(results)").fetchall()
    }
    connection.close()

    assert {"runs", "results"}.issubset(tables)
    assert {
        "sample_index",
        "judge_used",
        "judge_error",
        "error_type",
        "error_message",
        "error_details",
    }.issubset(result_columns)


def test_benchmark_database_resolves_directories_and_stems(tmp_path):
    directory = tmp_path / "benchmarks"
    directory.mkdir()

    assert benchmark_database_path(directory) == directory / "benchmarks.db"
    assert benchmark_database_path(tmp_path / "named") == tmp_path / "named" / "benchmarks.db"

    connection, cursor = connect_to_benchmark_database(directory)
    tables = {
        row[0]
        for row in cursor.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()
    }
    connection.close()

    assert {"benchmarks", "benchmark_entries"}.issubset(tables)


def test_benchmark_database_can_require_an_existing_file(tmp_path):
    path = tmp_path / "missing" / "benchmarks.db"

    with pytest.raises(FileNotFoundError):
        connect_to_benchmark_database(path, noexist_ok=False)


def test_result_database_migrates_legacy_schema(tmp_path):
    path = tmp_path / "legacy.db"
    connection = sqlite3.connect(path)
    cursor = connection.cursor()
    cursor.execute("CREATE TABLE runs (id INTEGER PRIMARY KEY)")
    cursor.execute("CREATE TABLE results (run_id INTEGER)")
    connection.commit()
    connection.close()

    connection, cursor = connect_to_result_database(path)
    run_columns = {row[1] for row in cursor.execute("PRAGMA table_info(runs)").fetchall()}
    result_columns = {
        row[1] for row in cursor.execute("PRAGMA table_info(results)").fetchall()
    }
    connection.close()

    assert {"sample_start", "sample_end", "benchmark_size"}.issubset(run_columns)
    assert {
        "sample_index",
        "judge_evaluation",
        "judge_used",
        "judge_error",
        "error_details",
    }.issubset(result_columns)


def test_results_use_sample_indices_across_model_runs(tmp_path):
    path = tmp_path / "results.db"
    connection, cursor = connect_to_result_database(path)
    for model in ("model-a", "model-b"):
        cursor.execute(
            """
            INSERT INTO runs (
                model, benchmark, modulation, system_prompt,
                sample_start, sample_end, benchmark_size, time_start
            ) VALUES (?, 'toy', 'plain', 'prompt', 4, 6, 10, 'now')
            """,
            (model,),
        )
        run_id = cursor.execute("SELECT last_insert_rowid()").fetchone()[0]
        for question in ("q4", "q5"):
            cursor.execute(
                """
                INSERT INTO results (
                    run_id, question, truth, prediction, thoughts, correct
                ) VALUES (?, ?, 'answer', 'answer', '', 1)
                """,
                (run_id, question),
            )
    connection.commit()
    connection.close()

    rows = get_results(path)

    assert [row["index"] for row in rows] == [4, 5, 4, 5]
    assert [row["sample_index"] for row in rows] == [4, 5, 4, 5]


def test_analysis_queries_return_run_summaries_and_result_details(tmp_path):
    path = tmp_path / "results.db"
    connection, cursor = connect_to_result_database(path)
    cursor.execute(
        """
        INSERT INTO runs (
            model, benchmark, modulation, system_prompt,
            sample_start, sample_end, benchmark_size, time_start
        ) VALUES ('model', 'toy', 'plain', 'system', 7, 9, 20, 'now')
        """
    )
    run_id = cursor.lastrowid
    cursor.execute(
        """
        INSERT INTO results (
            run_id, sample_index, question, truth, prediction, thoughts,
            correct, prompt_tokens, completion_tokens, reasoning_tokens,
            judge_evaluation, judge_reasoning_tokens, error_type
        ) VALUES (?, 7, 'question', 'truth', 'prediction', 'thinking',
                  0, 10, 5, 3, '{"correct": false}', 2, 'answer_format')
        """,
        (run_id,),
    )
    result_id = cursor.lastrowid
    connection.commit()
    connection.close()

    summaries = list_runs(path)
    assert summaries[0]["run_id"] == run_id
    assert summaries[0]["completed"] == 1
    assert summaries[0]["incorrect_count"] == 1
    assert summaries[0]["error_count"] == 1
    assert summaries[0]["accuracy"] == 0

    detail = get_result_detail(path, result_id)
    assert detail is not None
    assert detail["sample_index"] == 7
    assert detail["thinking"] == "thinking"
    assert detail["system_prompt"] == "system"
    assert detail["total_tokens"] == 15


def test_delete_run_removes_all_owned_records(tmp_path):
    path = tmp_path / "results.db"
    connection, cursor = connect_to_result_database(path)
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
    result_id = cursor.lastrowid
    cursor.execute(
        """
        INSERT INTO result_human_reviews (result_id, run_id, verdict, created_at)
        VALUES (?, ?, 1, 'now')
        """,
        (result_id, run_id),
    )
    cursor.execute(
        """
        INSERT INTO result_judgements (
            result_id, run_id, judge_name, provider, model, system_prompt,
            request_options, configuration_hash, verdict, created_at
        ) VALUES (?, ?, 'judge', 'provider', 'model', 'system', '{}', 'hash', 1, 'now')
        """,
        (result_id, run_id),
    )
    cursor.execute(
        """
        INSERT INTO posthoc_judge_jobs (job_id, run_id, state, payload_json, updated_at)
        VALUES ('job', ?, 'done', '{}', 'now')
        """,
        (run_id,),
    )
    cursor.execute(
        """
        INSERT INTO debug_events (
            job_id, sequence, run_id, timestamp, stage, payload_json
        ) VALUES ('job', 1, ?, 'now', 'result', '{}')
        """,
        (run_id,),
    )
    connection.commit()
    connection.close()

    assert delete_run(path, run_id) == {"run_id": run_id, "deleted": True}
    assert delete_run(path, run_id) is None

    connection = sqlite3.connect(path)
    for table in (
        "runs",
        "results",
        "result_human_reviews",
        "result_judgements",
        "posthoc_judge_jobs",
        "debug_events",
    ):
        assert connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0
    connection.close()
