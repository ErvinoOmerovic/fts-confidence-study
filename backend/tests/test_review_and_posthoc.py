import json
from typing import Any

from src.database import connect_to_result_database, review_result
from src.evaluation.posthoc_judge import PosthocJudgeManager, _load_candidates
from src.models import ChatResponse, ModelClient


class FakeJudgeClient(ModelClient):
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def generate(self, model, messages, **kwargs):
        self.calls.append({"model": model, "messages": messages, "kwargs": kwargs})
        return ChatResponse(
            content='{"correct": true, "reasoning": "Equivalent."}',
            reasoning_tokens=3,
        )


def _insert_run_and_result(path, *, judge_evaluation=None):
    connection, cursor = connect_to_result_database(path)
    cursor.execute(
        """
        INSERT INTO runs (model, benchmark, modulation, system_prompt, time_start)
        VALUES ('model', 'benchmark', 'plain', '', 'now')
        """
    )
    run_id = cursor.lastrowid
    cursor.execute(
        """
        INSERT INTO results (
            run_id, question, truth, prediction, thoughts, correct,
            deterministic_correct, judge_correct, judge_evaluation
        ) VALUES (?, 'question', 'truth', 'prediction', '', 0, 0, NULL, ?)
        """,
        (run_id, judge_evaluation),
    )
    result_id = cursor.lastrowid
    connection.commit()
    connection.close()
    return int(run_id), int(result_id)


def test_human_review_overrides_and_can_restore_the_prior_verdict(tmp_path):
    path = tmp_path / "results.db"
    _run_id, result_id = _insert_run_and_result(path)

    reviewed = review_result(path, result_id, True)
    assert reviewed is not None
    assert reviewed["correct"] is True
    assert reviewed["deterministic_correct"] is False
    assert reviewed["human_correct"] is True

    cleared = review_result(path, result_id, None)
    assert cleared is not None
    assert cleared["correct"] is False
    assert cleared["human_correct"] is None

    connection, _cursor = connect_to_result_database(path)
    history = connection.execute(
        "SELECT verdict FROM result_human_reviews WHERE result_id = ? ORDER BY id",
        (result_id,),
    ).fetchall()
    connection.close()
    assert [row[0] for row in history] == [1, None]


def test_posthoc_candidates_exclude_legacy_judged_results(tmp_path):
    path = tmp_path / "results.db"
    run_id, result_id = _insert_run_and_result(path)
    assert [item["result_id"] for item in _load_candidates(path, run_id=run_id)] == [
        result_id
    ]

    connection, cursor = connect_to_result_database(path)
    cursor.execute(
        "UPDATE results SET judge_evaluation = 'already judged' WHERE rowid = ?",
        (result_id,),
    )
    connection.commit()
    connection.close()
    assert _load_candidates(path, run_id=run_id) == []


def test_posthoc_job_persists_verdict_audit_and_status(tmp_path, monkeypatch):
    database_path = tmp_path / "results.db"
    model_config_path = tmp_path / "models.toml"
    judge_config_path = tmp_path / "judges.toml"
    model_config_path.write_text(
        """
[providers.local]
type = "openai"
base_url = "http://localhost:1234/v1"

[[models]]
name = "judge-model"
provider = "local"
model = "real-judge"
""".strip()
    )
    judge_config_path.write_text(
        """
[[judge]]
name = "answer-judge"
provider = "local"
model = "judge-model"
system_prompt = "Judge persisted answers."
""".strip()
    )
    run_id, result_id = _insert_run_and_result(database_path)
    client = FakeJudgeClient()
    monkeypatch.setattr(
        "src.evaluation.posthoc_judge.create_model_client", lambda _provider: client
    )

    manager = PosthocJudgeManager()
    job = manager.submit(
        run_id=run_id,
        judge="answer-judge",
        database_path=database_path,
        model_config_path=model_config_path,
        judge_config_path=judge_config_path,
        background=False,
    )

    assert job["state"] == "done"
    assert job["total"] == 1
    assert job["accepted"] == 1
    assert len(client.calls) == 1

    connection, cursor = connect_to_result_database(database_path)
    result = cursor.execute(
        "SELECT correct, deterministic_correct, judge_correct FROM results WHERE rowid = ?",
        (result_id,),
    ).fetchone()
    audit = cursor.execute(
        "SELECT judge_name, provider, model, verdict FROM result_judgements"
    ).fetchone()
    # prism_v2 stored the same run job payload with an additional pretest_id.
    stored = connection.execute(
        "SELECT payload_json FROM posthoc_judge_jobs WHERE job_id = ?",
        (job["job_id"],),
    ).fetchone()
    compatible_payload = json.loads(stored[0])
    compatible_payload["pretest_id"] = None
    connection.execute(
        "UPDATE posthoc_judge_jobs SET payload_json = ? WHERE job_id = ?",
        (json.dumps(compatible_payload), job["job_id"]),
    )
    connection.commit()
    connection.close()
    assert result == (1, 0, 1)
    assert audit == ("answer-judge", "local", "real-judge", 1)

    recovered = PosthocJudgeManager()
    recovered.recover(database_path)
    assert recovered.status(job["job_id"])["state"] == "done"
