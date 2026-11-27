
import pytest

from src.database import connect_to_result_database
from src.database.results_repository import get_result_detail


@pytest.mark.parametrize("legacy", [False, True])
def test_detail_preserves_run_relative_legacy_indexes(tmp_path, legacy):
    path = tmp_path / "results.db"
    con, cur = connect_to_result_database(path)
    for run_id, start in [(1, 10), (2, 30)]:
        cur.execute(
            "INSERT INTO runs (id, model, benchmark, modulation, system_prompt, "
            "sample_start) VALUES (?, 'm', 'b', 'plain', 'system', ?)",
            (run_id, start),
        )
    for row_id, run_id, index in [(2, 1, 42), (4, 2, None), (8, 1, None)]:
        cur.execute(
            "INSERT INTO results (rowid, run_id, sample_index, question, truth, "
            "prediction, thoughts, correct) VALUES (?, ?, ?, 'q', 'a', 'a', 'thinking', 1)",
            (row_id, run_id, index),
        )
    if legacy:
        cur.execute("ALTER TABLE results DROP COLUMN sample_index")
    con.commit()
    con.close()

    first = get_result_detail(path, 2)
    second = get_result_detail(path, 8)
    other = get_result_detail(path, 4)
    assert first is not None and first["sample_index"] == (10 if legacy else 42)
    assert second is not None and second["sample_index"] == 11
    assert other is not None and other["sample_index"] == 30
    assert second["thinking"] == "thinking"
    assert second["correct"] is True
    assert get_result_detail(path, 999) is None


def test_stored_index_detail_does_not_scan_all_results(tmp_path, monkeypatch):
    from src.database import results_repository as repository

    path = tmp_path / "results.db"
    con, cur = connect_to_result_database(path)
    cur.execute(
        "INSERT INTO runs (id, model, benchmark, modulation, system_prompt) "
        "VALUES (1, 'm', 'b', 'plain', 'system')"
    )
    cur.executemany(
        "INSERT INTO results (run_id, sample_index, question, truth, prediction, "
        "thoughts, correct) VALUES (1, ?, 'q', 'a', 'a', '', 1)",
        [(index,) for index in range(5000)],
    )
    con.commit()
    con.close()

    original = repository.connect_readonly

    def limited_connection(database_path):
        connection = original(database_path)
        # Abort a query that executes 2,000 VM instructions: a full scan of
        # these 5,000 rows cannot pass, while a primary-key lookup easily does.
        connection.set_progress_handler(lambda: 1, 2000)
        return connection

    monkeypatch.setattr(repository, "connect_readonly", limited_connection)
    detail = get_result_detail(path, 5000)
    assert detail is not None and detail["sample_index"] == 4999
