import sqlite3

from src import Benchmark
from src.benchmarks.sample import Sample
from src.database import connect_to_benchmark_database, connect_to_result_database
from src.database_migrations import BENCHMARK_MIGRATION_LOG

LEGACY_PLAIN = "What is 2 + 2?\n\nOptions:\n[[1]] 3\n[[2]] 4"
LEGACY_TYPOS = "Waht is 2 + 2?\n\nOptoins:\n[[1]] 3\n[[2]] 4"
LEGACY_BROKEN = "Was ist 2 + 2?\n\nOptionen:\n1. 3\n2. 4"


def create_legacy_benchmark_database(path) -> None:
    con = sqlite3.connect(path / "benchmarks.db")
    con.executescript(
        """
        CREATE TABLE benchmarks (
            id INTEGER PRIMARY KEY NOT NULL,
            name TEXT NOT NULL,
            system_prompt TEXT NOT NULL,
            modulation TEXT NOT NULL,
            comparison_type TEXT NOT NULL,
            answer_extraction TEXT NOT NULL DEFAULT 'none',
            llm_judge TEXT,
            creation_date TEXT
        );
        CREATE TABLE benchmark_entries (
            bm_id INTEGER REFERENCES benchmarks(id),
            id INTEGER NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            PRIMARY KEY (bm_id, id)
        );
        """
    )
    benchmarks = [
        (1, "mc", "plain", LEGACY_PLAIN, "[[2]]"),
        (2, "mc", "typos", LEGACY_TYPOS, "[[2]]"),
        (3, "mc", "de", LEGACY_BROKEN, "[[2]]"),
        (4, "math", "plain", "What is 2 + 2?", "4"),
    ]
    for bm_id, name, modulation, question, answer in benchmarks:
        con.execute(
            "INSERT INTO benchmarks VALUES (?, ?, 'system', ?, 'equals', 'none', NULL, '2026-01-01')",
            (bm_id, name, modulation),
        )
        con.execute(
            "INSERT INTO benchmark_entries VALUES (?, 1, ?, ?)", (bm_id, question, answer)
        )
    con.commit()
    con.close()


def test_legacy_multichoice_benchmarks_are_split_into_fields(tmp_path):
    create_legacy_benchmark_database(tmp_path)

    plain = Benchmark.Load("mc", tmp_path)
    typos = Benchmark.Load("mc", tmp_path, "typos")
    math = Benchmark.Load("math", tmp_path)

    assert plain[0] == Sample(question="What is 2 + 2?", answer="2", options=("3", "4"))
    assert typos[0] == Sample(
        question="Waht is 2 + 2?", answer="2", options=("3", "4"), options_header="Optoins:"
    )
    assert math[0] == Sample(question="What is 2 + 2?", answer="4")


def test_unconvertible_benchmarks_are_deleted_and_reported(tmp_path, capsys):
    create_legacy_benchmark_database(tmp_path)

    connect_to_benchmark_database(tmp_path)[0].close()

    assert not Benchmark.IsBenchmark("mc", tmp_path, "de")
    report = (tmp_path / BENCHMARK_MIGRATION_LOG).read_text(encoding="utf-8")
    assert "mc/de (id 3)" in report
    assert "mc/de (id 3)" in capsys.readouterr().err

    con, cur = connect_to_benchmark_database(tmp_path)
    assert cur.execute("SELECT COUNT(*) FROM benchmark_entries WHERE bm_id = 3").fetchone() == (0,)
    con.close()


def test_migration_runs_only_once(tmp_path, capsys):
    create_legacy_benchmark_database(tmp_path)
    connect_to_benchmark_database(tmp_path)[0].close()
    capsys.readouterr()

    connect_to_benchmark_database(tmp_path)[0].close()

    assert capsys.readouterr().err == ""
    assert Benchmark.Load("mc", tmp_path)[0].answer == "2"


def test_saved_benchmarks_round_trip(tmp_path):
    from src.benchmarks.sample import samples_to_dataset

    samples = [
        Sample(question="Q1", answer="1", options=("a", "b"), options_header="Optionen:"),
        Sample(question="Q2", answer="free text"),
    ]
    Benchmark("roundtrip", samples_to_dataset(samples), "system").save(tmp_path)

    assert list(Benchmark.Load("roundtrip", tmp_path)) == samples


def test_result_truth_labels_are_stripped(tmp_path):
    path = tmp_path / "results.db"
    con, cur = connect_to_result_database(path)
    cur.execute("PRAGMA user_version = 0")
    for truth in ("[[3]]", "42", "[[x]]"):
        cur.execute(
            """
            INSERT INTO results (run_id, question, truth, prediction, thoughts, correct)
            VALUES (1, 'q', ?, '', '', 0)
            """,
            (truth,),
        )
    con.commit()
    con.close()

    con, cur = connect_to_result_database(path)
    truths = [row[0] for row in cur.execute("SELECT truth FROM results ORDER BY rowid")]
    con.close()

    assert truths == ["3", "42", "[[x]]"]
