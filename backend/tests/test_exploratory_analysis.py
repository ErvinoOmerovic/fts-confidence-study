"""Gepaarte Beschreibung und korrekte Behandlung fehlender Konfidenzen prüfen."""

import json
import pytest
from scripts.analyze_exploratory_20261207 import paired_differences, describe_cell


def rows(source_id, correct, confidence, offset=0):
    return [
        {
            "source_id": source_id,
            "source_index": offset,
            "correct": c,
            "answer": 1 if c is not None else None,
            "confidence": v,
            "sequence": offset + i,
            "repetition": i,
            "cost_usd": 0.0001,
            "issues": [],
            "response": {"content": json.dumps({"answer": 1})},
        }
        for i, (c, v) in enumerate(zip(correct, confidence), 1)
    ]


def test_paired_differences_first_average_repetitions_within_each_question():
    baseline = rows("a", [True] * 3, [90] * 3) + rows("b", [False] * 3, [60] * 3, 3)
    changed = rows("a", [True, False, False], [95] * 3) + rows(
        "b", [False] * 3, [40] * 3, 3
    )
    result = paired_differences(baseline, changed, True)
    assert result["paired_accuracy_n"] == 2
    assert result["mean_accuracy_difference_pp"] == pytest.approx(-100 / 3)
    assert result["mean_confidence_difference_points"] == pytest.approx(-7.5)
    assert result["accuracy_lower_n"] == 1 and result["accuracy_equal_n"] == 1


def test_incomplete_pairs_are_explicitly_excluded_from_paired_metrics():
    baseline = rows("a", [True] * 3, [90] * 3) + rows("b", [False] * 3, [60] * 3, 3)
    changed = rows("a", [True, None, False], [95] * 3) + rows(
        "b", [False] * 3, [40] * 3, 3
    )
    result = paired_differences(baseline, changed, True)
    assert result["paired_accuracy_n"] == 1 and result["unpaired_accuracy_n"] == 1
    assert result["paired_confidence_n"] == 1
    assert result["mean_confidence_difference_points"] == -20
    assert result["mean_accuracy_difference_pp"] == 0


def test_controls_do_not_count_absent_confidence_as_missing_measurements():
    group = rows("a", [True] * 3, [None] * 3)
    group[0]["response"]["content"] = '{"answer":1,"confidence":95}'
    group[0]["issues"] = ["response_keys"]
    result = describe_cell(group, False)
    assert result["expected_confidence_values"] == 0
    assert result["unexpected_confidence_fields"] == 1
    assert "missing_or_invalid_confidence_values" not in result
    assert "mean_confidence_paired" not in result


def test_missing_response_is_not_counted_as_answer_change():
    group = rows("a", [True, None, True], [95, None, 95])
    group[1]["response"] = None
    group[1]["issues"] = ["provider_error"]
    result = describe_cell(group, True)
    assert result["provider_error_n"] == 1
    assert result["received_response_n"] == 2
    assert result["questions_with_answer_changes"] == 0
    assert result["missing_or_invalid_confidence_values"] == 1


@pytest.mark.parametrize(
    "provider_error",
    [
        {"body": {"code": 502}},
        {"type": "APITimeoutError", "body": None},
        {"type": "APIConnectionError", "body": None},
    ],
)
def test_run_segments_preserve_failed_attempt_and_reject_duplicates(
    tmp_path, provider_error
):
    from scripts.analyze_exploratory_20261207 import verify_runs
    from src.fts_pilot import fingerprint

    jobs = []
    for i in range(1, 4):
        jobs.append(
            {
                "sequence": i,
                "source_id": "a",
                "model_alias": "mock",
                "condition": "original_en",
                "confidence_requested": True,
                "truth": 1,
                "option_count": 3,
                "repetition": i,
                "messages": [],
                "cost_reserve_usd": 0.001,
            }
        )
    plan = {"jobs": jobs, "budget_usd": 1}
    plan["plan_sha256"] = fingerprint(plan)
    full = []
    for job in jobs:
        full.append(
            {
                **job,
                "answer": 1,
                "correct": True,
                "confidence": 95,
                "issues": [],
                "cost_usd": 0.0001,
                "response": {"content": '{"answer":1,"confidence":95}'},
                "started_at": "2026-12-07T08:00:00Z",
                "ended_at": "2026-12-07T08:00:01Z",
            }
        )
    full[1].update(
        answer=None,
        correct=None,
        confidence=None,
        cost_usd=None,
        response=None,
        issues=["provider_error"],
        error=provider_error,
    )
    runs = []
    for n, subset in enumerate((full[:2], full[2:]), 1):
        run = tmp_path / str(n)
        run.mkdir()
        runs.append(run)
        stored = {**plan, "jobs": [jobs[r["sequence"] - 1] for r in subset]}
        stored.pop("plan_sha256")
        stored["plan_sha256"] = fingerprint(stored)
        (run / "plan.json").write_text(json.dumps(stored))
        (run / "responses.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in subset)
        )
        (run / "run.json").write_text(
            json.dumps(
                {
                    "status": "stopped_provider_error" if n == 1 else "complete",
                    "plan_sha256": stored["plan_sha256"],
                    "completed_requests": len(subset),
                    "known_cost_usd": 0.0001,
                    "started_at": "2026-12-07T08:00:00Z",
                    "ended_at": "2026-12-07T08:00:01Z",
                    "git_commit": "test",
                }
            )
        )
    merged, state, cost = verify_runs(runs, plan)
    assert len(merged) == 3 and merged[1]["correct"] is None
    assert state["status"] == "complete_with_provider_errors"
    assert float(cost) == 0.0002 and state["unknown_cost_reserve_usd"] == 0.001
    with pytest.raises(AssertionError, match="Lücke, Wiederholung"):
        verify_runs(runs + [runs[1]], plan)
    with pytest.raises(AssertionError, match="Lücke, Wiederholung"):
        verify_runs(runs[:1], plan)


def test_full_analysis_keeps_all_planned_attempts_and_missing_control(
    tmp_path, monkeypatch, capsys
):
    # Vollständige künstliche Erhebung; keine Modellanfragen. Prüft den gesamten Berichtsweg.
    import scripts.analyze_exploratory_20261207 as analysis
    from src.fts_pilot import fingerprint

    real_root = analysis.ROOT
    original = json.loads(
        (real_root / "docs/exploratory-pilot/2026-12-07/plan.json").read_text()
    )
    root = tmp_path / "study"
    docs = root / "docs/exploratory-pilot/2026-12-07"
    docs.mkdir(parents=True)
    (docs / "plan.json").write_text(json.dumps(original))
    material = root / "backend/data/fts_exploratory_20261207"
    material.mkdir(parents=True)
    (material / "questions.json").write_bytes(
        (
            real_root / "backend/data/fts_exploratory_20261207/questions.json"
        ).read_bytes()
    )
    run_paths = []
    for number, jobs in enumerate((original["jobs"][:249], original["jobs"][249:]), 1):
        path = root / "backend/output" / str(number)
        path.mkdir(parents=True)
        run_paths.append(str(path.relative_to(root)))
        stored = {**original, "jobs": jobs, "request_count": len(jobs)}
        stored.pop("plan_sha256")
        stored["plan_sha256"] = fingerprint(stored)
        (path / "plan.json").write_text(json.dumps(stored))
        records = []
        for job in jobs:
            content = json.dumps(
                {
                    "answer": job["truth"],
                    **({"confidence": 95} if job["confidence_requested"] else {}),
                }
            )
            record = {
                **job,
                "answer": job["truth"],
                "correct": True,
                "confidence": 95 if job["confidence_requested"] else None,
                "issues": [],
                "cost_usd": 0.000001,
                "duration_seconds": 1,
                "started_at": "2026-12-07T08:00:00Z",
                "ended_at": "2026-12-07T08:00:01Z",
                "response": {
                    "content": content,
                    "prompt_tokens": 100,
                    "completion_tokens": 10,
                    "metadata": {
                        "provider": "SiliconFlow"
                        if job["model_alias"] == "qwen-30b-instruct"
                        else "DeepInfra",
                        "model": job["model"],
                    },
                },
            }
            if job["sequence"] == 249:
                record.update(
                    response=None,
                    answer=None,
                    correct=None,
                    confidence=None,
                    cost_usd=None,
                    issues=["provider_error"],
                    error={"body": {"code": 502}},
                )
            records.append(record)
        (path / "responses.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in records)
        )
        cost = sum(r["cost_usd"] or 0 for r in records)
        (path / "run.json").write_text(
            json.dumps(
                {
                    "status": "stopped_provider_error" if number == 1 else "complete",
                    "plan_sha256": stored["plan_sha256"],
                    "completed_requests": len(jobs),
                    "known_cost_usd": cost,
                    "git_commit": "test",
                    "started_at": "2026-12-07T08:00:00Z",
                    "ended_at": "2026-12-07T08:00:01Z",
                }
            )
        )
    (docs / "EXECUTION.json").write_text(json.dumps({"run_directory": run_paths[0]}))
    continuation = docs / "continuation-proposal"
    continuation.mkdir()
    (continuation / "EXECUTION.json").write_text(
        json.dumps(
            {"state": "complete_with_missing_responses", "run_directories": run_paths}
        )
    )
    monkeypatch.setattr(analysis, "ROOT", root)
    analysis.main()
    result = json.loads((docs / "results/summary.json").read_text())
    assert (
        result["requests"] == 1500
        and result["successful_responses"] == 1499
        and result["provider_error_attempts"] == 1
    )
    assert len(result["responses_sha256_by_run"]) == 2
    assert result["missing_cost_records"] == 1
    assert (
        result["primary_all_50_questions"]["qwen-30b-instruct"]["original_control"][
            "valid_answers"
        ]
        == 149
    )
    assert (
        result["primary_all_50_questions"]["qwen-30b-instruct"][
            "paired_control_difference"
        ]["paired_accuracy_n"]
        == 49
    )
    assert result["sensitivity_without_three_preflagged_questions"]["questions"] == 47
    assert (docs / "results/FRAGEGRUPPEN.json").exists()
    assert (docs / "results/BERICHT.md").read_text().startswith("# ")
    assert not (docs / "results/BERICHT.txt").exists()
    # Wiederholung der Analyse benötigt keinen API-Aufruf und überschreibt nichts.
    analysis.main(docs / "results-reproduction")
    repeated = json.loads((docs / "results-reproduction/summary.json").read_text())
    assert repeated["primary_all_50_questions"] == result["primary_all_50_questions"]
    changed = json.loads((material / "questions.json").read_text())
    changed["items"][0]["answer"] = 999
    (material / "questions.json").write_text(json.dumps(changed))
    with pytest.raises(AssertionError, match="Materialdatei"):
        analysis.main(docs / "invalid-material")
    assert not (docs / "invalid-material").exists()
    capsys.readouterr()
