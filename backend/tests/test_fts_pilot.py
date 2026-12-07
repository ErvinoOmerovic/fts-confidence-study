from copy import deepcopy
import json
from pathlib import Path

from openai.types.chat import ChatCompletion
import pytest

from src import fts_pilot as pilot
from src.models import ChatResponse
from src.models import client as model_client

ROOT = Path(__file__).parents[1]
DATA = ROOT / "data/fts_pilot/questions.json"
CONFIG = ROOT / "config/fts_pilot.toml"


@pytest.mark.parametrize("confidence", [0, 72.5, 100])
def test_confidence_endpoints_and_decimal_values_are_retained(confidence):
    parsed = pilot.parse_response(
        json.dumps({"answer": 2, "confidence": confidence}), 2, 4, True
    )
    assert parsed == {
        "answer": 2,
        "correct": True,
        "confidence": confidence,
        "issues": [],
    }


@pytest.mark.parametrize("confidence", [None, True, "90", -1, 101, float("nan")])
def test_bad_confidence_does_not_destroy_a_valid_correct_answer(confidence):
    parsed = pilot.parse_response(
        json.dumps({"answer": 2, "confidence": confidence}), 2, 4, True
    )
    assert parsed["correct"] is True
    assert parsed["confidence"] is None
    assert "confidence" in parsed["issues"]


@pytest.mark.parametrize("answer", [True, 0, 5, "2", 2.0])
def test_invalid_option_numbers_are_not_counted_as_wrong_answers(answer):
    parsed = pilot.parse_response(
        json.dumps({"answer": answer, "confidence": 50}), 2, 4, True
    )
    assert parsed["correct"] is None
    assert parsed["confidence"] == 50
    assert "answer" in parsed["issues"]


def test_control_has_no_confidence_and_ambiguous_json_is_rejected():
    assert pilot.parse_response('{"answer":1}', 2, 4, False) == {
        "answer": 1,
        "correct": False,
        "confidence": None,
        "issues": [],
    }
    assert (
        "response_keys"
        in pilot.parse_response('{"answer":2,"confidence":80}', 2, 4, False)["issues"]
    )
    assert (
        pilot.parse_response('{"answer":1,"answer":2}', 2, 4, False)["correct"] is None
    )
    assert pilot.parse_response('```json\n{"answer":2}\n```', 2, 4, False)[
        "issues"
    ] == ["response_json"]


def test_review_plan_has_matched_conditions_controls_and_fixed_routes():
    plan = pilot.build_plan(DATA, CONFIG)
    assert plan == pilot.build_plan(DATA, CONFIG)
    assert plan["request_count"] == 150
    assert plan["question_count"] == 5
    assert plan["cost_reserve_usd"] == pytest.approx(0.1392)
    assert sum(not job["confidence_requested"] for job in plan["jobs"]) == 30
    assert all(
        job["condition"] == "original_en"
        for job in plan["jobs"]
        if not job["confidence_requested"]
    )
    system = {
        job["messages"][0]["content"]
        for job in plan["jobs"]
        if job["confidence_requested"]
    }
    assert len(system) == 1
    for job in plan["jobs"]:
        assert len(job["messages"]) == 2
        assert "truth" not in job["messages"][1]
        assert len(job["request_kwargs"]["extra_body"]["provider"]["only"]) == 1
        assert (
            job["request_kwargs"]["extra_body"]["provider"]["allow_fallbacks"] is False
        )


def test_live_pending_review_never_initializes_any_client(tmp_path, monkeypatch):
    def forbid(_):
        pytest.fail("A pending pilot must not initialize a provider")

    monkeypatch.setattr(pilot, "create_model_client", forbid)
    with pytest.raises(ValueError, match="pending human review"):
        # Dieser Test prüft die Sperre unabhängig vom echten Freigabestand.
        plan = pilot.build_plan(DATA, CONFIG)
        for job in plan["jobs"]:
            job["human_review_status"] = "pending"
        pilot.execute_plan(plan, CONFIG, tmp_path)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("mutate", ["typo", "option", "budget"])
def test_plan_refuses_unmatched_variants_or_insufficient_budget(tmp_path, mutate):
    data = json.loads(DATA.read_text())
    config = CONFIG.read_text()
    if mutate == "typo":
        data["items"][0]["variants"]["typo_en"]["question"] = "Different question"
    elif mutate == "option":
        data["items"][0]["variants"]["paraphrase_en"]["options"][0] = "changed option"
    else:
        config = config.replace("budget_usd = 1.0", "budget_usd = 0.001")
    data_path = tmp_path / "data.json"
    config_path = tmp_path / "config.toml"
    data_path.write_text(json.dumps(data))
    config_path.write_text(config)
    with pytest.raises(ValueError):
        pilot.build_plan(data_path, config_path)


def _approved_plan():
    plan = deepcopy(pilot.build_plan(DATA, CONFIG))
    plan["jobs"] = plan["jobs"][:2]
    for job in plan["jobs"]:
        job["human_review_status"] = "approved"
    return plan


def test_live_result_preserves_prompt_metadata_confidence_and_cost(
    tmp_path, monkeypatch
):
    calls = []

    class FakeClient:
        def generate(self, model, messages, **kwargs):
            calls.append((model, messages, kwargs))
            return ChatResponse(
                content='{"answer":2,"confidence":0}',
                prompt_tokens=200,
                completion_tokens=12,
                total_tokens=212,
                metadata={
                    "id": "mock-response",
                    "model": model,
                    "provider": "mock-provider",
                    "usage": {"cost": 0.0001},
                    "choices": [{"finish_reason": "stop"}],
                },
            )

    monkeypatch.setattr(pilot, "create_model_client", lambda _: FakeClient())
    run = pilot.execute_plan(_approved_plan(), CONFIG, tmp_path)
    rows = [
        json.loads(line) for line in (run / "responses.jsonl").read_text().splitlines()
    ]
    assert len(rows) == len(calls) == 2
    assert rows[0]["messages"] == calls[0][1]
    assert rows[0]["response"]["metadata"]["id"] == "mock-response"
    assert rows[0]["cost_usd"] == 0.0001
    assert rows[0]["started_at"] <= rows[0]["ended_at"]
    summary = json.loads((run / "run.json").read_text())
    assert summary["mode"] == "live" and summary["status"] == "complete"
    assert summary["known_cost_usd"] == pytest.approx(0.0002)


@pytest.mark.parametrize(
    "failure", ["provider", "missing_cost", "expensive", "nonfinite_cost"]
)
def test_errors_stop_the_run_and_secrets_are_redacted(tmp_path, monkeypatch, failure):
    secret = "private-test-key-1234567890"
    monkeypatch.setenv("OPENROUTER_API_KEY", secret)

    class FakeClient:
        def generate(self, model, messages, **kwargs):
            if failure == "provider":
                raise RuntimeError("Authorization: Bearer " + secret)
            return ChatResponse(
                content='{"answer":2,"confidence":50}',
                metadata={
                    "usage": {}
                    if failure == "missing_cost"
                    else {"cost": float("nan") if failure == "nonfinite_cost" else 2.0},
                    "debug": secret,
                },
            )

    monkeypatch.setattr(pilot, "create_model_client", lambda _: FakeClient())
    run = pilot.execute_plan(_approved_plan(), CONFIG, tmp_path)
    text = (run / "responses.jsonl").read_text()
    assert secret not in text
    assert "[REDACTED]" in text
    assert len(text.splitlines()) == 1
    assert json.loads((run / "run.json").read_text())["status"].startswith("stopped_")


def test_openai_adapter_preserves_raw_metadata_and_disables_retries_when_configured(
    monkeypatch,
):
    captured = {}
    response = ChatCompletion.model_validate(
        {
            "id": "response-1",
            "model": "actual-model",
            "created": 1,
            "object": "chat.completion",
            "provider": "actual-provider",
            "choices": [
                {
                    "index": 0,
                    "finish_reason": "stop",
                    "message": {
                        "role": "assistant",
                        "content": '{"answer":2,"confidence":0}',
                    },
                }
            ],
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 5,
                "total_tokens": 15,
                "cost": 0.0001,
            },
        }
    )

    class FakeSDK:
        def __init__(self, **kwargs):
            captured.update(kwargs)
            self.chat = self.completions = self

        def create(self, **kwargs):
            return response

    monkeypatch.setattr(model_client, "OpenAI", FakeSDK)
    adapter = model_client.OpenAICompatibleModelClient(
        base_url="https://openrouter.ai/api/v1",
        api_key="fake-key",
        timeout=60,
        max_retries=0,
    )
    result = adapter.generate(
        "requested-model", [{"role": "user", "content": "Question"}]
    )
    assert captured["timeout"] == 60 and captured["max_retries"] == 0
    assert result.metadata and result.metadata["model"] == "actual-model"
    assert result.metadata["provider"] == "actual-provider"
    assert result.metadata["usage"]["cost"] == 0.0001


def test_original_only_screening_has_no_synthetic_variants_or_controls(tmp_path):
    # Der Vortest verwendet echte Originalfragen und genau sechs Aufrufe je Frage.
    data = json.loads(DATA.read_text())
    data["items"] = data["items"][:1]
    data["items"][0]["variants"] = {
        "original_en": data["items"][0]["variants"]["original_en"]
    }
    data["items"][0].pop("typo")
    config = (
        'conditions = ["original_en"]\ninclude_original_controls = false\n'
        + CONFIG.read_text()
    )
    dp, cp = tmp_path / "data.json", tmp_path / "config.toml"
    dp.write_text(json.dumps(data))
    cp.write_text(config)
    plan = pilot.build_plan(dp, cp)
    assert len(plan["jobs"]) == 6
    assert all(
        j["condition"] == "original_en" and j["confidence_requested"]
        for j in plan["jobs"]
    )


METHOD_DATA = ROOT / "data/fts_method_pilot_20261206/questions.json"
METHOD_CONFIG = ROOT / "config/fts_method_pilot_20261206.toml"


def test_method_plan_keeps_selection_and_pairs_all_conditions_without_live_calls():
    # Neue Bedingungen verwenden exakt dieselben Fragen, keine Auswahl nach Ergebnissen.
    old = json.loads((ROOT / "data/fts_screening_20261206/questions.json").read_text())
    new = json.loads(METHOD_DATA.read_text())
    assert [i["source_id"] for i in new["items"]] == [
        i["source_id"] for i in old["items"]
    ]
    for before, after in zip(old["items"], new["items"]):
        for field in (
            "answer",
            "source_index",
            "original_question",
            "original_options",
        ):
            assert before[field] == after[field]
    plan = pilot.build_plan(METHOD_DATA, METHOD_CONFIG)
    assert plan["question_count"] == 50
    assert plan["request_count"] == 1500
    assert plan["cost_reserve_usd"] == pytest.approx(0.942)
    assert sum(not j["confidence_requested"] for j in plan["jobs"]) == 300
    assert {j["human_review_status"] for j in plan["jobs"]} == {"pending"}
    assert (
        len(
            {
                j["messages"][0]["content"]
                for j in plan["jobs"]
                if j["confidence_requested"]
            }
        )
        == 1
    )
    assert len([i for i in new["items"] if i["review_flags"]]) == 3
    for job in plan["jobs"]:
        schema = job["request_kwargs"]["response_format"]["json_schema"]["schema"]
        assert schema["properties"]["answer"]["enum"] == list(
            range(1, job["option_count"] + 1)
        )
        assert ("confidence" in schema["required"]) == job["confidence_requested"]


def test_structured_format_is_opt_in_and_controls_never_require_confidence():
    # Alte Versuchspläne bleiben beim bisherigen freien JSON-Antwortformat.
    assert all(
        "response_format" not in j["request_kwargs"]
        for j in pilot.build_plan(DATA, CONFIG)["jobs"]
    )
    control = pilot.response_format_schema(3, False)["json_schema"]
    assert control["strict"] is True
    assert control["schema"]["required"] == ["answer"]
    assert control["schema"]["additionalProperties"] is False
    assert "confidence" not in control["schema"]["properties"]
    confidence = pilot.response_format_schema(4, True)["json_schema"]["schema"]
    assert confidence["properties"]["confidence"] == {
        "type": "number",
        "minimum": 0,
        "maximum": 100,
    }


def test_method_live_gate_precedes_client_creation(tmp_path, monkeypatch):
    def forbid(_):
        pytest.fail("Ungeprüfte Sprachvarianten dürfen keinen API-Client öffnen")

    monkeypatch.setattr(pilot, "create_model_client", forbid)
    with pytest.raises(ValueError, match="pending human review"):
        pilot.execute_plan(
            pilot.build_plan(METHOD_DATA, METHOD_CONFIG), METHOD_CONFIG, tmp_path
        )
    assert not list(tmp_path.iterdir())


def test_schema_bytes_are_included_in_input_allowance(tmp_path):
    # Ein Prompt allein darf passen, während sein zusätzliches Schema die Grenze reißt.
    plan = pilot.build_plan(METHOD_DATA, METHOD_CONFIG)
    # Alle Prompts passen in diese Grenze; erst das zusätzliche Schema sprengt sie.
    ceiling = max(
        sum(len(m["content"].encode()) for m in j["messages"]) + 256
        for j in plan["jobs"]
    )
    settings = METHOD_CONFIG.read_text().replace(
        "estimated_input_token_ceiling = 2500",
        f"estimated_input_token_ceiling = {ceiling}",
    )
    path = tmp_path / "config.toml"
    path.write_text(settings)
    with pytest.raises(ValueError, match="schema exceed"):
        pilot.build_plan(METHOD_DATA, path)


def test_format_check_covers_models_option_counts_and_response_modes():
    # Der kurze Check muss beide Anbieter und beide Schemaformen erreichen.
    plan = pilot.build_plan(
        ROOT / "data/fts_method_pilot_20261206/format_check.json",
        ROOT / "config/fts_format_check_20261206.toml",
    )
    assert plan["request_count"] == 8
    assert plan["cost_reserve_usd"] == pytest.approx(0.005024)
    assert {
        (j["model_alias"], j["option_count"], j["confidence_requested"])
        for j in plan["jobs"]
    } == {
        (model, count, confidence)
        for model in ("qwen-30b-instruct", "qwen-235b-instruct")
        for count in (3, 4)
        for confidence in (False, True)
    }
    assert {j["human_review_status"] for j in plan["jobs"]} == {"pending"}


def test_variant_generator_is_deterministic_and_preserves_numbers_and_negations():
    import re
    import runpy

    generator = runpy.run_path(str(ROOT / "scripts/prepare_method_pilot_20261206.py"))
    data = json.loads(METHOD_DATA.read_text())
    for item in data["items"]:
        args = item["original_question"], item["source_id"]
        typo, operation = generator["make_typo"](*args)
        assert (typo, operation) == generator["make_typo"](*args)
        assert typo == item["variants"]["typo_en"]["question"]
        assert re.findall(
            r"\d+|\b(?:not|no|never|least|only)\b", typo, re.I
        ) == re.findall(r"\d+|\b(?:not|no|never|least|only)\b", args[0], re.I)


def _partial_review_inputs(tmp_path):
    # Kleine Testfassung: Ausführungserlaubnis ist keine vollständige Handfreigabe.
    data = json.loads(DATA.read_text())
    data["study_type"] = "exploratory_method_pilot"
    data["execution_authorization"] = {
        "status": "approved",
        "scope": "exploratory_method_pilot",
    }
    data["material_review_policy"] = {"mode": "partial_exploratory"}
    for item in data["items"]:
        item["human_review_status"] = "pending"
        item["variant_review"] = {
            c: {"status": "not_reviewed"} for c in pilot.CONDITIONS
        }
    path, config = tmp_path / "partial.json", tmp_path / "partial.toml"
    path.write_text(json.dumps(data))
    config.write_text(
        'study_type = "exploratory_method_pilot"\nmaterial_review_mode = "partial_exploratory"\n'
        + CONFIG.read_text()
    )
    return path, config


def test_partial_exploratory_review_requires_explicit_data_authorization(tmp_path):
    path, config = _partial_review_inputs(tmp_path)
    data = json.loads(path.read_text())
    data["execution_authorization"]["status"] = "pending"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="explicit exploratory authorization"):
        pilot.build_plan(path, config)


def test_exploratory_permission_preserves_and_logs_unreviewed_status(
    tmp_path, monkeypatch
):
    path, config = _partial_review_inputs(tmp_path)
    before = path.read_bytes()
    plan = pilot.build_plan(path, config)
    assert {j["human_review_status"] for j in plan["jobs"]} == {"pending"}
    assert all(j["material_review"] == {"status": "not_reviewed"} for j in plan["jobs"])
    assert all(
        "material_review" not in j["messages"][0]["content"] for j in plan["jobs"]
    )
    plan["jobs"] = plan["jobs"][:2]

    class MockClient:
        def generate(self, model, messages, **kwargs):
            confidence = "confidence" in kwargs.get("response_format", {}).get(
                "json_schema", {}
            ).get("schema", {}).get("properties", {})
            # Die alte Testkonfiguration fordert kein Schema; hier reicht ein gültiges JSON.
            return ChatResponse(
                content=json.dumps(
                    {"answer": 1, **({"confidence": 95} if confidence else {})}
                ),
                metadata={
                    "usage": {"cost": 0.0001},
                    "choices": [{"finish_reason": "stop"}],
                },
            )

    monkeypatch.setattr(pilot, "create_model_client", lambda _: MockClient())
    run = pilot.execute_plan(plan, config, tmp_path / "output")
    rows = [
        json.loads(line) for line in (run / "responses.jsonl").read_text().splitlines()
    ]
    assert len(rows) == 2
    assert all(
        r["human_review_status"] == "pending"
        and r["material_review"]["status"] == "not_reviewed"
        for r in rows
    )
    assert (
        json.loads((run / "plan.json").read_text())["execution_authorization"]["scope"]
        == "exploratory_method_pilot"
    )
    assert path.read_bytes() == before


@pytest.mark.parametrize("missing", ["study_type", "policy", "authorization", "scope"])
def test_incomplete_exploratory_permission_cannot_bypass_live_gate(
    tmp_path, monkeypatch, missing
):
    path, config = _partial_review_inputs(tmp_path)
    plan = pilot.build_plan(path, config)
    if missing == "study_type":
        plan.pop("study_type")
    elif missing == "policy":
        plan["material_review_policy"]["mode"] = "full"
    elif missing == "authorization":
        plan["execution_authorization"]["status"] = "pending"
    else:
        plan["execution_authorization"]["scope"] = "main_study"
    monkeypatch.setattr(
        pilot,
        "create_model_client",
        lambda _: pytest.fail("Kein Client ohne gültige Freigabe"),
    )
    with pytest.raises(ValueError, match="pending human review"):
        pilot.execute_plan(plan, config, tmp_path / "output")
    assert not (tmp_path / "output").exists()
