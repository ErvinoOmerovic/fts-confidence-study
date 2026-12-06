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
