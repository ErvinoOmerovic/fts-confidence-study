from datasets import Dataset
import pytest

from src.benchmarks.benchmark import Benchmark
from src.benchmarks.sample import Sample, samples_to_dataset
from src.evaluation.answers import AnswerExtraction
from src.models import ChatResponse, ModelClient


class StaticClient(ModelClient):
    def __init__(self, content: str) -> None:
        self.content = content

    def generate(self, model, messages, **kwargs):
        return ChatResponse(content=self.content)


def test_last_line_extraction_accepts_numeric_answer_after_reasoning():
    benchmark = Benchmark(
        "numericextraction",
        Dataset.from_dict({"question": ["What is 40 + 2?"], "answer": ["42"]}),
        "Put the final answer on the last line.",
        answer_extraction="last_line",
    )

    result = next(
        benchmark.evaluate_model(
            "model",
            client=StaticClient("40 + 2 = 42\n\nFinal answer: 42"),
        )
    )

    assert result.correct is True
    assert result.error_type is None


def choice_benchmark(answer_extraction: AnswerExtraction) -> Benchmark:
    sample = Sample(question="Pick B.", answer="2", options=("A", "B", "C"))
    return Benchmark(
        "choiceextraction",
        samples_to_dataset([sample]),
        "Answer with [[x]].",
        answer_extraction=answer_extraction,
    )


def test_last_line_extraction_accepts_bracketed_answer_after_reasoning():
    benchmark = choice_benchmark("last_line")

    result = next(
        benchmark.evaluate_model(
            "model",
            client=StaticClient("B is the matching option.\n[[2]]"),
        )
    )

    assert result.correct is True
    assert result.error_type is None
    assert result.truth == "2"
    assert result.question == "Pick B.\n\nOptions:\n[[1]] A\n[[2]] B\n[[3]] C"


@pytest.mark.parametrize(
    ("answer_extraction", "response", "correct"),
    [
        ("none", "[[2]]", True),
        ("none", "2", False),
        ("whole", "Option [[2]] is right, the other 3 are not.", True),
        ("whole", "I pick 2.", False),
        ("whole", "Not [[3]], but [[2]].", True),
    ],
)
def test_choice_answers_are_compared_by_option_label(answer_extraction, response, correct):
    result = next(
        choice_benchmark(answer_extraction).evaluate_model(
            "model", client=StaticClient(response)
        )
    )

    assert result.correct is correct


def test_last_line_extraction_rejects_wrong_final_answer():
    benchmark = Benchmark(
        "wrongextraction",
        Dataset.from_dict({"question": ["What is 40 + 2?"], "answer": ["42"]}),
        "Put the final answer on the last line.",
        answer_extraction="last_line",
    )

    result = next(
        benchmark.evaluate_model(
            "model",
            client=StaticClient("40 + 2 = 42\n41"),
        )
    )

    assert result.correct is False
    assert result.error_type is None


def test_last_line_extraction_reports_missing_final_answer():
    benchmark = Benchmark(
        "missingextraction",
        Dataset.from_dict({"question": ["What is 40 + 2?"], "answer": ["42"]}),
        "Put the final answer on the last line.",
        answer_extraction="last_line",
    )

    result = next(
        benchmark.evaluate_model(
            "model",
            client=StaticClient("The result is forty two."),
        )
    )

    assert result.correct is False
    assert result.error_type == "answer_format"
    assert result.error_message == "Response does not end with an extractable final answer."


def test_exact_comparison_remains_default():
    benchmark = Benchmark(
        "exactdefault",
        Dataset.from_dict({"question": ["What is 40 + 2?"], "answer": ["42"]}),
        "Return only the answer.",
    )

    result = next(
        benchmark.evaluate_model(
            "model",
            client=StaticClient("Final answer: 42"),
        )
    )

    assert result.correct is False
    assert result.error_type == "answer_format"


def test_answer_extraction_is_saved_with_benchmark(tmp_path):
    benchmark = Benchmark(
        "savedextraction",
        Dataset.from_dict({"question": ["What is 40 + 2?"], "answer": ["42"]}),
        "Put the final answer on the last line.",
        answer_extraction="last_line",
    )

    benchmark.save(tmp_path)
    loaded = Benchmark.Load("savedextraction", tmp_path)

    assert loaded.answer_extraction == "last_line"


def test_latest_matching_variant_can_be_selected_for_evaluation(tmp_path):
    dataset = Dataset.from_dict({"question": ["What is 40 + 2?"], "answer": ["42"]})
    Benchmark("latestvariant", dataset, "Return only the answer.").save(tmp_path)
    Benchmark(
        "latestvariant",
        dataset,
        "Put the final answer on the last line.",
        answer_extraction="last_line",
    ).save(tmp_path)

    with pytest.raises(ValueError, match="Could not identify benchmark"):
        Benchmark.Load("latestvariant", tmp_path)

    loaded = Benchmark.Load("latestvariant", tmp_path, prefer_latest=True)

    assert loaded.system_prompt == "Put the final answer on the last line."
    assert loaded.answer_extraction == "last_line"
