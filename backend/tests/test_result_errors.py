from src.evaluation.errors import classify_result_error, infer_expected_format
from datasets import Dataset

from src.benchmarks.benchmark import Benchmark
from src.models import ModelClient


def test_classifies_empty_response():
    result = classify_result_error("1", "", expected_format="option")

    assert result is not None
    assert result.type == "empty_response"


def test_classifies_empty_bracketed_choice():
    result = classify_result_error("1", "[[]]", expected_format="option")

    assert result is not None
    assert result.type == "answer_format"
    assert result.details["observed_format"] == "empty_brackets"


def test_classifies_explanatory_choice_response():
    result = classify_result_error("2", "The answer is [[2]].", expected_format="option")

    assert result is not None
    assert result.type == "answer_format"


def test_classifies_bare_number_for_choice_as_format_error():
    result = classify_result_error("2", "2", expected_format="option")

    assert result is not None
    assert result.type == "answer_format"


def test_classifies_non_numeric_math_response():
    result = classify_result_error("42", "forty two")

    assert result is not None
    assert result.type == "answer_format"


def test_accepts_expected_formats():
    assert classify_result_error("2", "[[2]]", expected_format="option") is None
    assert classify_result_error("42", "42") is None
    assert infer_expected_format("2") == "number"
    assert infer_expected_format("free form") == "free_text"


class FailingClient(ModelClient):
    def generate(self, model, messages, **kwargs):
        raise TimeoutError("provider timed out")


def test_evaluate_model_tracks_provider_error():
    benchmark = Benchmark(
        "providererrortest",
        Dataset.from_dict({"question": ["q"], "answer": ["42"]}),
        "Answer with a number.",
    )

    result = next(benchmark.evaluate_model("model", client=FailingClient()))

    assert result.correct is False
    assert result.prediction == ""
    assert result.error_type == "provider_error"
    assert "TimeoutError" in result.error_details
