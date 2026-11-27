"""Transform source datasets into PRISM benchmark question/answer datasets."""

import re
from collections.abc import Callable, Mapping
from typing import Any

from datasets import Dataset

from .sample import Sample, samples_to_dataset


def extract_substring_fn(
    pattern: str | re.Pattern[str], group: str
) -> Callable[[str], str]:
    """Return a function that extracts a named regex group from a string."""

    def extract_substring(string: str) -> str:
        match = re.match(pattern, string, re.DOTALL)
        if match is None:
            raise ValueError(f"String '{string}' did not match the pattern '{pattern}'")
        return match.group(group)

    return extract_substring


def _extractor(pattern: str | None, group: str) -> Callable[[str], str]:
    if pattern is None:
        pattern = rf"^(?P<{group}>.*)$"
    if f"?P<{group}>" not in pattern:
        raise ValueError(f"Regex '{pattern}' does not contain a {group} group")
    return extract_substring_fn(pattern, group)


def _field_value(row: Mapping[str, Any], field: str) -> Any:
    """Read a column or a dotted path into a nested dataset field."""
    if field in row:
        return row[field]
    value: Any = row
    for part in field.split("."):
        if not isinstance(value, Mapping) or part not in value:
            raise ValueError(f"Dataset field '{field}' does not exist.")
        value = value[part]
    return value


def _option_values(row: Mapping[str, Any], field: str) -> tuple[str, ...]:
    value = _field_value(row, field)
    if not isinstance(value, (list, tuple)) or not value:
        raise ValueError(f"Dataset field '{field}' must be a non-empty list.")
    return tuple(str(option) for option in value)


def convert_dataset(
    dataset: Dataset,
    question_field: str,
    answer_field: str,
    options_field: str | None = None,
    answer_index_base: int | None = None,
    question_regex: str | None = None,
    answer_regex: str | None = None,
    options_labels_field: str | None = None,
) -> Dataset:
    """Convert a dataset to PRISM's sample schema (see ``Sample``).

    Multiple-choice answers are converted to the one-based option index; the
    options are kept separately and only rendered into the prompt at evaluation.
    Fields may be dotted paths, e.g. ``choices.text``. With an options labels
    field, answers are matched to those labels rather than interpreted as indices.
    """
    if options_labels_field is not None:
        if options_field is None:
            raise ValueError("options_labels_field requires options_field.")
        if answer_index_base is not None:
            raise ValueError("Use options_labels_field or answer_index_base, not both.")
    question_extractor = _extractor(question_regex, "QUESTION")
    answer_extractor = _extractor(answer_regex, "ANSWER")

    samples: list[Sample] = []
    for item in dataset:
        question = question_extractor(str(_field_value(item, question_field)))
        answer = answer_extractor(str(_field_value(item, answer_field)))
        options: tuple[str, ...] | None = None
        if options_field is not None:
            options = _option_values(item, options_field)
            if options_labels_field is not None:
                labels = _option_values(item, options_labels_field)
                if len(labels) != len(options) or len(set(labels)) != len(labels):
                    raise ValueError("Option labels must be unique and match the options.")
                if answer not in labels:
                    raise ValueError("Correct answer does not match any option label.")
                answer = str(labels.index(answer) + 1)
            elif answer_index_base is not None:
                index = int(answer) - answer_index_base + 1
                if not 1 <= index <= len(options):
                    raise ValueError("Correct answer index is outside the options.")
                answer = str(index)
        samples.append(Sample(question=question, answer=answer, options=options))

    return samples_to_dataset(samples)
