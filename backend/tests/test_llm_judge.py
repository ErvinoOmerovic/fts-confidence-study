import sqlite3
from typing import Any

from datasets import Dataset

from src.evaluation.judge import evaluate_with_llm_judge
from src.evaluation.judge_config import load_judge_registry
from src.evaluation.judge_runner import LLMJudgeRunner
from src.benchmarks.benchmark import Benchmark
from src.models import ChatResponse, ModelClient
from src.models.config import ModelConfig, ModelRegistry, ProviderConfig
from src.database import connect_to_database
from src.database import get_results_for_retry
from src.api.run_manager import discover_run_options


class FakeJudgeClient(ModelClient):
    def __init__(self, response: ChatResponse) -> None:
        self.response = response
        self.calls: list[dict[str, Any]] = []

    def generate(self, model, messages, **kwargs):
        self.calls.append({"model": model, "messages": messages, "kwargs": kwargs})
        return self.response


def test_evaluate_with_llm_judge_parses_json_verdict():
    client = FakeJudgeClient(
        ChatResponse(
            content='{"correct": true, "reasoning": "Matches the reference."}',
            reasoning_tokens=7,
        )
    )

    result = evaluate_with_llm_judge(
        client=client,
        model="judge-model",
        question="2+2?",
        reference_answer="4",
        candidate_answer="4",
    )

    assert result.correct is True
    assert (
        result.evaluation == '{"correct": true, "reasoning": "Matches the reference."}'
    )
    assert result.reasoning_tokens == 7


def test_load_judge_registry_reads_named_judge(tmp_path):
    path = tmp_path / "judges.toml"
    path.write_text(
        """
[[judge]]
name = "math_judge"
provider = "local"
model = "judge-model"
system_prompt = "Judge math answers."
""".strip()
    )

    registry = load_judge_registry(path)

    judge = registry.resolve("math_judge")
    assert judge.provider == "local"
    assert judge.model == "judge-model"
    assert judge.system_prompt == "Judge math answers."


def test_llm_judge_runner_uses_referenced_judge_prompt():
    client = FakeJudgeClient(
        ChatResponse(
            content='{"correct": true, "reasoning": "Accepted."}',
            reasoning_tokens=5,
        )
    )
    model_registry = ModelRegistry(
        providers={"local": ProviderConfig(name="local", type="openai")},
        models={
            "local": [
                ModelConfig(name="judge-model", provider="local", model="real-model")
            ]
        },
    )
    judge_registry = load_judge_registry_fixture(
        name="math_judge",
        provider="local",
        model="judge-model",
        system_prompt="Use the custom judge prompt.",
    )
    runner = LLMJudgeRunner(
        registry=model_registry,
        judge_registry=judge_registry,
        create_model_client=lambda provider: client,
        create_request_kwargs=lambda provider, model: {"temperature": 0},
    )
    benchmark = Benchmark(
        name="math",
        dataset=Dataset.from_dict({"question": ["2+2?"], "answer": ["4"]}),
        system_prompt="Answer.",
        llm_judge={"enabled": True, "judge": "math_judge"},
    )
    result = next(benchmark.evaluate_model("candidate", client=client))

    evaluation = runner.evaluate_result(benchmark=benchmark, result=result)

    assert evaluation.correct is True
    assert evaluation.reasoning_tokens == 5
    assert client.calls[-1]["model"] == "real-model"
    assert client.calls[-1]["messages"][0] == {
        "role": "system",
        "content": "Use the custom judge prompt.",
    }
    assert client.calls[-1]["kwargs"] == {"temperature": 0}


def test_llm_judge_runner_returns_deterministic_result_when_judge_fails():
    client = FakeJudgeClient(ChatResponse(content="not a verdict"))
    model_registry = ModelRegistry(
        providers={"local": ProviderConfig(name="local", type="openai")},
        models={
            "local": [
                ModelConfig(name="judge-model", provider="local", model="real-model")
            ]
        },
    )
    runner = LLMJudgeRunner(
        registry=model_registry,
        create_model_client=lambda provider: client,
        create_request_kwargs=lambda provider, model: {},
    )
    benchmark = Benchmark(
        name="math",
        dataset=Dataset.from_dict({"question": ["2+2?"], "answer": ["4"]}),
        system_prompt="Answer.",
        llm_judge={
            "enabled": True,
            "provider": "local",
            "model": "judge-model",
        },
    )
    result = next(
        benchmark.evaluate_model(
            "candidate",
            client=FakeJudgeClient(ChatResponse(content="4")),
        )
    )

    evaluation = runner.evaluate_result_safely(benchmark=benchmark, result=result)

    assert evaluation.correct is True
    assert evaluation.used is True
    assert evaluation.evaluation is None
    assert "did not return a JSON object" in (evaluation.error or "")


def test_discover_run_options_resolves_referenced_judge(tmp_path):
    model_config_path = tmp_path / "models.toml"
    model_config_path.write_text(
        """
[providers.local]
type = "openai"

[[models]]
name = "judge-model"
provider = "local"
""".strip()
    )
    judge_config_path = tmp_path / "judges.toml"
    judge_config_path.write_text(
        """
[[judge]]
name = "math_judge"
provider = "local"
model = "judge-model"
system_prompt = "Judge math answers."
""".strip()
    )
    benchmark_path = tmp_path / "benchmarks.db"
    Benchmark(
        name="math",
        dataset=Dataset.from_dict({"question": ["2+2?"], "answer": ["4"]}),
        system_prompt="Answer.",
        llm_judge={"enabled": True, "judge": "math_judge"},
    ).save(benchmark_path)

    options = discover_run_options(
        model_config_path=model_config_path,
        benchmark_path=benchmark_path,
        judge_config_path=judge_config_path,
    )

    assert options["judges"]["math"]["plain"] == {
        "enabled": True,
        "judge": "math_judge",
        "provider": "local",
        "model": "judge-model",
        "save_output": True,
    }


def load_judge_registry_fixture(
    *, name: str, provider: str, model: str, system_prompt: str
):
    from src.evaluation.judge_config import JudgeDefinition, JudgeRegistry

    return JudgeRegistry(
        judges={
            name: JudgeDefinition(
                name=name,
                provider=provider,
                model=model,
                system_prompt=system_prompt,
            )
        }
    )


def test_evaluate_with_llm_judge_tolerates_invalid_reasoning_escapes():
    client = FakeJudgeClient(
        ChatResponse(
            content='{"correct": true, "reasoning": "Uses x \\in G."}',
            reasoning_tokens=3,
        )
    )

    result = evaluate_with_llm_judge(
        client=client,
        model="judge-model",
        question="q",
        reference_answer="a",
        candidate_answer="a",
    )

    assert result.correct is True
    assert result.evaluation == '{"correct": true, "reasoning": "Uses x \\in G."}'
    assert result.reasoning_tokens == 3


def test_connect_to_database_adds_judge_columns(tmp_path):
    path = tmp_path / "results.db"
    with sqlite3.connect(path) as con:
        con.execute(
            """
            CREATE TABLE results (
                run_id INTEGER,
                question TEXT NOT NULL,
                truth TEXT NOT NULL,
                prediction TEXT NOT NULL,
                thoughts TEXT NOT NULL,
                correct INTEGER NOT NULL,
                time FLOAT,
                prompt_tokens INTEGER,
                completion_tokens INTEGER,
                reasoning_tokens INTEGER
            )
            """
        )

    con, cur = connect_to_database(path)
    try:
        columns = {row[1] for row in cur.execute("PRAGMA table_info(results)")}
    finally:
        con.close()

    assert "judge_evaluation" in columns
    assert "judge_reasoning_tokens" in columns
    assert "error_type" in columns
    assert "error_message" in columns
    assert "error_details" in columns


def test_get_results_for_retry_returns_only_errored_rows(tmp_path):
    path = tmp_path / "results.db"
    con, cur = connect_to_database(path)
    try:
        cur.execute(
            """
            INSERT INTO runs (model, benchmark, modulation, system_prompt, time_start)
            VALUES (?, ?, ?, ?, ?)
            """,
            ("model-a", "gsm8k", "plain", "prompt", "now"),
        )
        run_id = cur.execute("SELECT last_insert_rowid()").fetchone()[0]
        cur.execute(
            """
            INSERT INTO results (
                run_id, question, truth, prediction, thoughts, correct,
                error_type, error_message, error_details
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (run_id, "q1", "42", "", "", 0, "provider_error", "failed", "{}"),
        )
        errored_rowid = cur.execute("SELECT last_insert_rowid()").fetchone()[0]
        cur.execute(
            """
            INSERT INTO results (
                run_id, question, truth, prediction, thoughts, correct
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (run_id, "q2", "43", "43", "", 1),
        )
        clean_rowid = cur.execute("SELECT last_insert_rowid()").fetchone()[0]
        con.commit()
    finally:
        con.close()

    rows = get_results_for_retry(path, [errored_rowid, clean_rowid])

    assert [row["result_id"] for row in rows] == [errored_rowid]
    assert rows[0]["question"] == "q1"
