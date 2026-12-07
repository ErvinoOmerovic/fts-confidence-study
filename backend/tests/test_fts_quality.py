"""Methodische Sperren, unveränderte Eingaben und prüfbare Rohprotokolle testen."""

from copy import deepcopy
import json
from pathlib import Path

import pytest

from src import fts_quality as quality
from src.models import ChatResponse

ROOT = Path(__file__).parents[1]
DATA = ROOT / "data/fts_method_pilot_20261206/questions.json"
CONFIG = ROOT / "config/fts_quality_20261206.toml"


def verdict(value="pass"):
    return json.dumps(
        {
            **dict.fromkeys(quality.FACETS, value),
            "reason": "Konkrete Textstellen geprüft.",
        }
    )


@pytest.fixture
def prepared(tmp_path):
    target = tmp_path / "preparation"
    quality.prepare(DATA, CONFIG, target)
    return target


def test_preparation_does_not_initialize_provider_and_has_blind_stratified_cases(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        quality,
        "create_model_client",
        lambda _: pytest.fail("Offline-Modus darf keinen Client öffnen"),
    )
    source_hash = quality.sha256(DATA)
    target = quality.prepare(DATA, CONFIG, tmp_path / "prepared")
    calibration = json.loads((target / "calibration-plan.json").read_text())
    screening = json.loads((target / "screening-plan.json").read_text())
    key = json.loads((target / "case-key.json").read_text())["cases"]
    assert calibration["request_count"] == 24
    assert screening["request_count"] == 150
    assert calibration["cost_reserve_usd"] + screening[
        "cost_reserve_usd"
    ] == pytest.approx(0.4888704)
    assert source_hash == quality.sha256(DATA)
    for plan in (calibration, screening):
        assert plan["plan_sha256"] == quality.fingerprint(
            {k: v for k, v in plan.items() if k != "plan_sha256"}
        )
        for job in plan["jobs"]:
            assert set(json.loads(job["messages"][1]["content"])) == {
                "original",
                "candidate",
                "condition",
            }
            assert set(job) == {
                "case_id",
                "messages",
                "request_kwargs",
                "cost_reserve_usd",
            }
            assert "expected" not in job["messages"][1]["content"]
    natural = [
        key[j["case_id"]]
        for j in calibration["jobs"]
        if "expected" not in key[j["case_id"]]
    ]
    assert {
        c: sum(r["condition"] == c for r in natural) for c in quality.CONDITIONS
    } == dict.fromkeys(quality.CONDITIONS, 4)
    blind = json.loads((target / "human-blind-review.json").read_text())
    assert len(blind["cases"]) == 24
    assert all(
        c["verdict"] is None and set(c) == {"case_id", "pair", "verdict", "notes"}
        for c in blind["cases"]
    )
    assert not blind["reviewed_before_judge"]
    assert len(quality.controls()) == 12
    assert sum(c["expected"] == "fail" for c in quality.controls()) == 6
    with pytest.raises(FileExistsError):
        quality.prepare(DATA, CONFIG, target)


@pytest.mark.parametrize(
    "content",
    [
        "{}",
        '{"meaning":"pass","meaning":"fail"}',
        "```json\n{}\n```",
        verdict().replace('"pass"', "true", 1),
        json.dumps({**dict.fromkeys(quality.FACETS, "pass"), "reason": ""}),
    ],
)
def test_invalid_judge_outputs_remain_invalid(content):
    assert quality.parse_verdict(content)["verdict"] == "invalid"


def test_facet_decision_is_derived_and_not_an_unchecked_overall_score():
    payload = json.loads(verdict())
    payload["negation"] = "unclear"
    assert quality.parse_verdict(json.dumps(payload))["verdict"] == "unclear"
    payload["meaning"] = "fail"
    assert quality.parse_verdict(json.dumps(payload))["verdict"] == "fail"


def test_input_whitelist_does_not_leak_answers_flags_or_previous_results():
    item = json.loads(DATA.read_text())["items"][0]
    baseline = quality.pair_payload(item, "translation_de")
    item.update(
        answer=999,
        review_flags=["SECRET_REFERENCE"],
        model_response="SECRET_RESPONSE",
        confidence=95,
    )
    assert quality.pair_payload(item, "translation_de") == baseline
    assert "SECRET" not in json.dumps(baseline)


def test_technical_checks_keep_originals_and_detect_structural_failures():
    data = json.loads(DATA.read_text())
    assert all(
        not quality.technical_issues(i, c)
        for i in data["items"]
        for c in quality.CONDITIONS
    )
    item = deepcopy(data["items"][0])
    item["variants"]["typo_en"]["question"] += " Extra sentence."
    assert "not_one_documented_adjacent_transposition" in quality.technical_issues(
        item, "typo_en"
    )
    item["variants"]["paraphrase_en"]["options"].reverse()
    assert "options_changed" in quality.technical_issues(item, "paraphrase_en")


def test_draft_live_gate_precedes_credentials_and_output_creation(
    prepared, tmp_path, monkeypatch
):
    plan = json.loads((prepared / "calibration-plan.json").read_text())
    monkeypatch.setattr(
        quality, "create_model_client", lambda _: pytest.fail("Gesperrt")
    )
    monkeypatch.setattr(
        quality, "load_dotenv", lambda _: pytest.fail("Keine Zugangsdaten laden")
    )
    with pytest.raises(ValueError, match="disabled"):
        quality.execute(plan, CONFIG, tmp_path / "output")
    assert not (tmp_path / "output").exists()


def make_live(tmp_path):
    config = tmp_path / "live.toml"
    config.write_text(
        CONFIG.read_text().replace("live_enabled = false", "live_enabled = true")
    )
    prep = quality.prepare(DATA, config, tmp_path / "live-preparation")
    human_path = prep / "human-blind-review.json"
    human = json.loads(human_path.read_text())
    human.update(
        reviewer="Testprüfung",
        reviewed_at_utc="2026-12-01T10:00:00+00:00",
        reviewed_before_judge=True,
    )
    key = json.loads((prep / "case-key.json").read_text())["cases"]
    for case in human["cases"]:
        case["verdict"] = key[case["case_id"]].get("expected", "pass")
    human_path.write_text(json.dumps(human))
    return config, prep, human_path


def mock_run(monkeypatch, config, prep, human_path, output, failure=None):
    plan = json.loads((prep / "calibration-plan.json").read_text())
    key = json.loads((prep / "case-key.json").read_text())["cases"]
    responses = [key[j["case_id"]].get("expected", "pass") for j in plan["jobs"]]
    calls = []

    class MockClient:
        def generate(self, model, messages, **kwargs):
            index = len(calls)
            calls.append(messages)
            if failure == "provider":
                raise RuntimeError("Bearer private-test-key-1234567890")
            label = "pass" if failure == "missed_control" else responses[index]
            return ChatResponse(
                content=verdict(label),
                metadata={
                    "model": model,
                    "provider": "mock",
                    "usage": {
                        "cost": None
                        if failure == "missing_cost"
                        else 2
                        if failure == "expensive"
                        else 0.0001
                    },
                    "choices": [
                        {
                            "finish_reason": "length"
                            if failure == "truncated"
                            else "stop"
                        }
                    ],
                },
            )

    monkeypatch.setattr(quality, "create_model_client", lambda _: MockClient())
    monkeypatch.setattr(quality, "load_dotenv", lambda _: None)
    run = quality.execute(plan, config, output, human_path=human_path)
    return run, calls


def test_real_adapter_boundary_preserves_auditable_data_and_validation_gates(
    tmp_path, monkeypatch
):
    config, prep, human_path = make_live(tmp_path)
    run, calls = mock_run(monkeypatch, config, prep, human_path, tmp_path / "runs")
    assert len(calls) == 24
    row = json.loads((run / "responses.jsonl").read_text().splitlines()[0])
    assert row["messages"] == calls[0]
    assert row["response"]["metadata"]["provider"] == "mock"
    assert row["started_at"] <= row["ended_at"]
    report = quality.validate_judge(prep, run, human_path, tmp_path / "validation.json")
    assert report["status"] == "acceptable_for_assisted_screening"
    assert report["controls_correct"] == 12 and report["natural_agreement"] == 12
    assert (
        quality.sha256(DATA)
        == json.loads((prep / "screening-plan.json").read_text())["data_sha256"]
    )
    # Schon ein nachträglich verändertes Urteil entwertet die blinde Kalibrierung.
    human = json.loads(human_path.read_text())
    human["cases"][0]["notes"] = "Nachträglich ergänzt"
    human_path.write_text(json.dumps(human))
    with pytest.raises(ValueError, match="changed after"):
        quality.validate_judge(prep, run, human_path, tmp_path / "changed.json")


@pytest.mark.parametrize("failure", ["missed_control", "truncated"])
def test_judge_validation_rejects_missed_controls_and_invalid_responses(
    tmp_path, monkeypatch, failure
):
    config, prep, human_path = make_live(tmp_path)
    run, _ = mock_run(monkeypatch, config, prep, human_path, tmp_path / "runs", failure)
    report = quality.validate_judge(prep, run, human_path, tmp_path / "validation.json")
    assert report["status"] == "needs_revision"


@pytest.mark.parametrize("failure", ["provider", "missing_cost", "expensive"])
def test_transport_and_cost_errors_stop_without_retry_or_secret_leak(
    tmp_path, monkeypatch, failure
):
    config, prep, human_path = make_live(tmp_path)
    monkeypatch.setenv("OPENROUTER_API_KEY", "private-test-key-1234567890")
    run, calls = mock_run(
        monkeypatch, config, prep, human_path, tmp_path / "runs", failure
    )
    assert len(calls) == 1
    assert json.loads((run / "run.json").read_text())["status"].startswith("stopped_")
    assert "private-test-key" not in (run / "responses.jsonl").read_text()


def test_missing_or_changed_review_and_missing_validation_block_before_client(
    tmp_path, monkeypatch
):
    config, prep, human_path = make_live(tmp_path)
    monkeypatch.setattr(
        quality, "create_model_client", lambda _: pytest.fail("Kein Client")
    )
    calibration = json.loads((prep / "calibration-plan.json").read_text())
    with pytest.raises(ValueError, match="Blind human review"):
        quality.execute(calibration, config, tmp_path / "runs")
    human = json.loads(human_path.read_text())
    human["cases"][0]["pair"]["candidate"]["question"] += "changed"
    human_path.write_text(json.dumps(human))
    with pytest.raises(ValueError, match="pair was changed"):
        quality.execute(calibration, config, tmp_path / "runs", human_path)
    screening = json.loads((prep / "screening-plan.json").read_text())
    with pytest.raises(ValueError, match="validation is required"):
        quality.execute(screening, config, tmp_path / "runs")
    tampered = deepcopy(calibration)
    tampered["jobs"][0]["messages"][0]["content"] = "other"
    with pytest.raises(ValueError, match="checksum"):
        quality.execute(tampered, config, tmp_path / "runs", human_path)


def test_operational_live_switch_preserves_blind_review_but_model_change_invalidates_plan(
    prepared, tmp_path
):
    plan = json.loads((prepared / "calibration-plan.json").read_text())
    config = tmp_path / "approved.toml"
    config.write_text(
        CONFIG.read_text().replace("live_enabled = false", "live_enabled = true")
    )
    quality._check_plan(plan, config)
    config.write_text(
        config.read_text().replace("temperature = 0.0", "temperature = 0.2")
    )
    with pytest.raises(ValueError, match="Configuration/code changed"):
        quality._check_plan(plan, config)


def test_screening_report_selects_a_reproducible_audit_and_never_approves_dataset(
    tmp_path, monkeypatch
):
    config, prep, human_path = make_live(tmp_path)
    calibration_run, _ = mock_run(
        monkeypatch, config, prep, human_path, tmp_path / "calibration"
    )
    validation_path = tmp_path / "validation.json"
    quality.validate_judge(prep, calibration_run, human_path, validation_path)
    plan = json.loads((prep / "screening-plan.json").read_text())

    class MockClient:
        def generate(self, model, messages, **kwargs):
            return ChatResponse(
                content=verdict(),
                metadata={
                    "usage": {"cost": 0.0001},
                    "choices": [{"finish_reason": "stop"}],
                },
            )

    monkeypatch.setattr(quality, "create_model_client", lambda _: MockClient())
    run = quality.execute(
        plan, config, tmp_path / "screening", validation_path=validation_path
    )
    report = quality.screening_report(prep, run, tmp_path / "report.json")
    repeated = quality.screening_report(prep, run, tmp_path / "report-again.json")
    assert report["status"] == "human_adjudication_pending"
    assert report["cases"] == repeated["cases"]
    assert (
        report["random_pass_audit_n"] == 29
    )  # 20% der 141 Fälle ohne Quellhinweis, aufgerundet.
    assert report["human_review_required_n"] == 38
    assert all(c["final_release"] == "pending" for c in report["cases"])
    assert quality.sha256(DATA) == plan["data_sha256"]
    # Auch ein nachträglich veränderter Kontrollschlüssel darf nicht akzeptiert werden.
    path = prep / "case-key.json"
    key = json.loads(path.read_text())
    key["cases"]["screening-001"]["source_review_flags"] = []
    key["cases"]["screening-001"]["key"] += "changed"
    path.write_text(json.dumps(key))
    with pytest.raises(ValueError, match="Case key was modified"):
        quality.screening_report(prep, run, tmp_path / "tampered.json")


def test_control_reference_disagreement_requires_revision(tmp_path, monkeypatch):
    config, prep, human_path = make_live(tmp_path)
    human = json.loads(human_path.read_text())
    key = json.loads((prep / "case-key.json").read_text())["cases"]
    control = next(c for c in human["cases"] if "expected" in key[c["case_id"]])
    control["verdict"] = "unclear"
    human_path.write_text(json.dumps(human))
    run, _ = mock_run(monkeypatch, config, prep, human_path, tmp_path / "runs")
    report = quality.validate_judge(prep, run, human_path, tmp_path / "validation.json")
    assert report["status"] == "needs_revision"
    assert report["human_controls_matching_expected"] == 11


def test_modified_original_selection_is_rejected_without_writing_outputs(tmp_path):
    source = json.loads(DATA.read_text())
    source["items"][0]["answer"] = 2 if source["items"][0]["answer"] == 1 else 1
    path = tmp_path / "changed.json"
    path.write_text(json.dumps(source))
    with pytest.raises(ValueError, match="Source selection"):
        quality.prepare(path, CONFIG, tmp_path / "output")
    assert not (tmp_path / "output").exists()
