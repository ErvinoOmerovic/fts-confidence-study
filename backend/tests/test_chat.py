import json

import pytest
from datasets import Dataset
from fastapi.testclient import TestClient

from src import Benchmark
from src.api import chat, run_manager
from src.api.app import app
from src.api.schemas import (
    ChatEvaluationRequest,
    ChatRunRequest,
)
from src.models import (
    ChatResponse,
    ChatStreamChunk,
    ModelClient,
    ModelConfig,
    ProviderConfig,
)


@pytest.fixture
def isolated_paths(tmp_path, monkeypatch):
    """Keep route tests away from the real benchmark and result databases."""
    monkeypatch.setattr(chat, "get_benchmark_path", lambda: tmp_path / "benchmarks.db")
    monkeypatch.setattr(run_manager, "get_benchmark_path", lambda: tmp_path / "benchmarks.db")
    monkeypatch.setenv("PRISM_DATABASE_PATH", str(tmp_path / "results.db"))


@pytest.fixture
def chat_benchmark_path(tmp_path, monkeypatch):
    plain = Benchmark(
        "gsm8k",
        Dataset.from_dict({"question": ["Q"], "answer": ["A"]}),
        "plain system",
        answer_extraction="last_line",
    )
    plain.save(tmp_path)

    modulated = Benchmark(
        "gsm8k",
        Dataset.from_dict({"question": ["[TestQ]Q"], "answer": ["[TestA]A"]}),
        "test system",
        _modulation="test",
    )
    modulated.save(tmp_path)

    monkeypatch.setattr(chat, "get_benchmark_path", lambda: tmp_path)
    return tmp_path


class FakeStreamingClient(ModelClient):
    def generate(self, model, messages, **kwargs):
        return ChatResponse(content="fallback")

    def stream_generate(self, model, messages, **kwargs):
        user_message = list(messages)[-1]["content"]
        if "fail" in user_message:
            raise TimeoutError("provider timed out")
        yield ChatStreamChunk(thinking="reason")
        yield ChatStreamChunk(content="hel")
        yield ChatStreamChunk(content="lo")
        yield ChatStreamChunk(
            done=True,
            response=ChatResponse(
                content="hello",
                prompt_tokens=3,
                completion_tokens=2,
                total_tokens=5,
            ),
        )


class FakeRegistry:
    providers = {
        "fake": ProviderConfig(name="fake", type="ollama", base_url=None),
    }

    def resolve_models(self, provider, names):
        if provider != "fake" or names != ["fake-model"]:
            raise ValueError("unknown model")
        return [ModelConfig(name="fake-model", provider="fake", model="fake-model")]


def test_chat_options_route_returns_provider_data(isolated_paths):
    client = TestClient(app)

    response = client.get("/api/chat/options")

    assert response.status_code == 200
    payload = response.json()
    assert "providers" in payload
    assert "benchmarks" in payload
    assert payload["sample_preview_limit"] == chat.SAMPLE_PREVIEW_LIMIT


def test_chat_sample_loads_plain_and_modulated_questions(chat_benchmark_path):
    payload = chat.get_chat_sample(
        benchmark="gsm8k",
        modulation="test",
        index=0,
    )

    assert payload["benchmark"] == "gsm8k"
    assert payload["index"] == 0
    assert payload["plain_question"]
    assert payload["modulated_question"].startswith("[TestQ]")
    assert payload["modulated_answer"].startswith("[TestA]")


def test_chat_invalid_sample_returns_404(isolated_paths):
    client = TestClient(app)

    response = client.get("/api/chat/sample/gsm8k/test/999999")

    assert response.status_code == 404


def test_chat_stream_rejects_unknown_provider():
    client = TestClient(app)

    response = client.post(
        "/api/chat/stream",
        json={
            "provider": "missing",
            "model": "fake-model",
            "comparison_modulation": "plain",
            "question": "What is 2+2?",
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize("temperature", [-0.1, 2.1])
def test_chat_stream_rejects_temperature_outside_supported_range(temperature):
    client = TestClient(app)

    response = client.post(
        "/api/chat/stream",
        json={
            "provider": "fake",
            "model": "fake-model",
            "comparison_modulation": "plain",
            "question": "What is 2+2?",
            "temperature": temperature,
        },
    )

    assert response.status_code == 422


def test_chat_stream_adapts_temperature_for_ollama(monkeypatch):
    captured_kwargs = []

    class CapturingClient(FakeStreamingClient):
        def stream_generate(self, model, messages, **kwargs):
            captured_kwargs.append(kwargs)
            yield from super().stream_generate(model, messages, **kwargs)

    monkeypatch.setattr(chat, "load_model_registry", lambda _: FakeRegistry())
    monkeypatch.setattr(chat, "create_model_client", lambda provider: CapturingClient())
    client = TestClient(app)

    response = client.post(
        "/api/chat/stream",
        json={
            "provider": "fake",
            "model": "fake-model",
            "comparison_modulation": "plain",
            "question": "Say hello.",
            "temperature": 0.7,
        },
    )

    assert response.status_code == 200
    assert captured_kwargs == [
        {"options": {"temperature": 0.7}},
        {"options": {"temperature": 0.7}},
    ]


def test_chat_stream_emits_lifecycle_events(monkeypatch):
    monkeypatch.setattr(chat, "load_model_registry", lambda _: FakeRegistry())
    monkeypatch.setattr(
        chat, "create_model_client", lambda provider: FakeStreamingClient()
    )
    client = TestClient(app)

    response = client.post(
        "/api/chat/stream",
        json={
            "provider": "fake",
            "model": "fake-model",
            "comparison_modulation": "plain",
            "question": "Say hello.",
            "modulated_question": "Say hello differently.",
        },
    )

    assert response.status_code == 200
    events = [json.loads(line)["event"] for line in response.text.splitlines()]
    assert events[0] == "start"
    assert "left_delta" in events
    assert "right_delta" in events
    assert "left_thinking_delta" in events
    assert "right_thinking_delta" in events
    assert "left_done" in events
    assert "right_done" in events
    assert events[-2:] == ["evaluation", "done"]


def test_chat_stream_allows_one_side_to_fail(monkeypatch):
    monkeypatch.setattr(chat, "load_model_registry", lambda _: FakeRegistry())
    monkeypatch.setattr(
        chat, "create_model_client", lambda provider: FakeStreamingClient()
    )
    client = TestClient(app)

    response = client.post(
        "/api/chat/stream",
        json={
            "provider": "fake",
            "model": "fake-model",
            "comparison_modulation": "plain",
            "question": "Say hello.",
            "modulated_question": "fail this side",
        },
    )

    assert response.status_code == 200
    payloads = [json.loads(line) for line in response.text.splitlines()]
    assert any(
        item["event"] == "error" and item["side"] == "right" for item in payloads
    )
    assert any(item["event"] == "left_done" for item in payloads)
    assert any(item["event"] == "right_done" for item in payloads)


def test_chat_evaluation_uses_comparison_type():
    result = chat.evaluate_chat(
        ChatEvaluationRequest(
            reference_answer="42",
            answer_left="42",
            answer_right="The answer is 42.",
            comparison_type="contains",
        )
    )

    assert result["left_correct"] is True
    assert result["right_correct"] is True


def test_chat_evaluation_uses_answer_extraction():
    result = chat.evaluate_chat(
        ChatEvaluationRequest(
            reference_answer="42",
            answer_left="Here is the reasoning.\n\nFinal answer: 42",
            answer_right="Different reasoning.\n42",
            answer_extraction="last_line",
        )
    )

    assert result["left_correct"] is True
    assert result["right_correct"] is True


def test_chat_evaluation_without_reference_is_ungraded():
    client = TestClient(app)

    response = client.post(
        "/api/chat/evaluate",
        json={"answer_left": "left", "answer_right": "right"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "left_correct": None,
        "right_correct": None,
        "error": None,
    }


def test_chat_prompt_pair_uses_modulated_system_prompt(chat_benchmark_path):
    payload = chat.get_chat_sample(
        benchmark="gsm8k",
        modulation="test",
        index=0,
    )

    prompts = chat._resolve_prompt_pair(
        ChatRunRequest(
            provider="fake",
            model="fake-model",
            benchmark="gsm8k",
            sample_index=0,
            comparison_modulation="test",
        )
    )

    assert prompts["system_prompt_left"] == payload["system_prompt_plain"]
    assert prompts["system_prompt_right"] == payload["system_prompt_modulated"]
    assert prompts["answer_extraction_left"] == "last_line"
    assert prompts["answer_extraction_right"] == "none"
