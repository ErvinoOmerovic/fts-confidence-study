import pytest
from datasets import Dataset

from src import convert_dataset
from src.benchmarks.sample import Sample, format_multichoice_options, render_prompt


def test_multiple_choice_zero_based_answers_are_shifted_to_display_labels():
    dataset = Dataset.from_dict(
        {
            "question": ["Pick the even number."],
            "choices": [["1", "2", "3", "4"]],
            "answer": [1],
        }
    )

    converted = convert_dataset(
        dataset,
        question_field="question",
        answer_field="answer",
        options_field="choices",
        answer_index_base=0,
    )

    sample = Sample.from_row(converted[0])
    assert sample == Sample(
        question="Pick the even number.",
        answer="2",
        options=("1", "2", "3", "4"),
    )
    assert render_prompt(sample) == (
        "Pick the even number.\n\n"
        "Options:\n"
        "[[1]] 1\n"
        "[[2]] 2\n"
        "[[3]] 3\n"
        "[[4]] 4"
    )


def test_convert_dataset_extracts_named_question_and_answer_groups():
    dataset = Dataset.from_dict(
        {"raw_question": ["Question: 2 + 2"], "raw_answer": ["Answer: 4"]}
    )

    converted = convert_dataset(
        dataset,
        question_field="raw_question",
        answer_field="raw_answer",
        question_regex=r"Question: (?P<QUESTION>.*)",
        answer_regex=r"Answer: (?P<ANSWER>.*)",
    )

    assert Sample.from_row(converted[0]) == Sample(question="2 + 2", answer="4")


@pytest.mark.parametrize(
    ("question_regex", "answer_regex", "message"),
    [
        (r"(?P<OTHER>.*)", None, "QUESTION group"),
        (None, r"(?P<OTHER>.*)", "ANSWER group"),
    ],
)
def test_convert_dataset_requires_named_extraction_groups(
    question_regex, answer_regex, message
):
    dataset = Dataset.from_dict({"question": ["Q"], "answer": ["A"]})

    with pytest.raises(ValueError, match=message):
        convert_dataset(
            dataset,
            question_field="question",
            answer_field="answer",
            question_regex=question_regex,
            answer_regex=answer_regex,
        )


def test_multiple_choice_formatting_and_answer_validation():
    assert format_multichoice_options(["one", "two"]) == "[[1]] one\n[[2]] two"
    dataset = Dataset.from_dict(
        {"question": ["Q"], "choices": [["one"]], "answer": ["not-an-index"]}
    )

    with pytest.raises(ValueError):
        convert_dataset(
            dataset,
            question_field="question",
            answer_field="answer",
            options_field="choices",
            answer_index_base=0,
        )



@pytest.mark.parametrize(
    ("labels", "answer", "expected"),
    [(["A", "B", "C"], "B", "2"), (["2", "4", "1"], "1", "3")],
)
def test_nested_options_use_source_labels_not_label_arithmetic(labels, answer, expected):
    dataset = Dataset.from_list([
        {"question": "Pick two.", "choices": {"text": ["one", "two", "three"],
         "label": labels}, "answerKey": answer}
    ])
    converted = convert_dataset(
        dataset, "question", "answerKey", options_field="choices.text",
        options_labels_field="choices.label",
    )
    assert Sample.from_row(converted[0]) == Sample(
        "Pick two.", expected, ("one", "two", "three")
    )


@pytest.mark.parametrize(
    ("options", "labels", "answer", "message"),
    [
        (["one", "two"], ["A", "A"], "A", "unique"),
        (["one", "two"], ["A"], "A", "match the options"),
        (["one", "two"], ["A", "B"], "C", "does not match"),
        ([], [], "A", "non-empty list"),
        ("not-a-list", ["A"], "A", "non-empty list"),
        (["one"], "A", "A", "non-empty list"),
    ],
)
def test_invalid_labeled_options_are_rejected(options, labels, answer, message):
    dataset = Dataset.from_list([
        {"question": "Q", "choices": {"text": options, "label": labels},
         "answerKey": answer}
    ])
    with pytest.raises(ValueError, match=message):
        convert_dataset(
            dataset, "question", "answerKey", options_field="choices.text",
            options_labels_field="choices.label",
        )


@pytest.mark.parametrize(
    ("options_field", "answer_index_base", "message"),
    [(None, None, "requires options_field"), ("choices.text", 0, "not both")],
)
def test_label_configuration_cannot_be_ambiguous(options_field, answer_index_base, message):
    with pytest.raises(ValueError, match=message):
        convert_dataset(
            Dataset.from_list([]), "question", "answerKey",
            options_field=options_field, answer_index_base=answer_index_base,
            options_labels_field="choices.label",
        )


def test_missing_nested_field_is_reported():
    dataset = Dataset.from_list([{"question": "Q", "answer": "A"}])
    with pytest.raises(ValueError, match="choices.text.*does not exist"):
        convert_dataset(dataset, "question", "answer", options_field="choices.text")


@pytest.mark.parametrize("answer", [-1, 2])
def test_indexed_answers_must_point_to_an_existing_option(answer):
    dataset = Dataset.from_dict(
        {"question": ["Q"], "choices": [["one", "two"]], "answer": [answer]}
    )
    with pytest.raises(ValueError, match="outside the options"):
        convert_dataset(dataset, "question", "answer", options_field="choices",
                        answer_index_base=0)
