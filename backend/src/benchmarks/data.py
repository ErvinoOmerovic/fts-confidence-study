"""Transform source datasets into PRISM benchmark question/answer datasets."""

import re
from collections.abc import Callable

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


def convert_dataset(
    dataset: Dataset,
    question_field: str,
    answer_field: str,
    options_field: str | None = None,
    answer_index_base: int | None = None,
    question_regex: str | None = None,
    answer_regex: str | None = None,
) -> Dataset:
    """Convert a dataset to PRISM's sample schema (see ``Sample``).

    Multiple-choice answers are converted to the one-based option index; the
    options are kept separately and only rendered into the prompt at evaluation.
    """
    question_extractor = _extractor(question_regex, "QUESTION")
    answer_extractor = _extractor(answer_regex, "ANSWER")

    samples: list[Sample] = []
    for item in dataset:
        question = question_extractor(str(item[question_field]))
        answer = answer_extractor(str(item[answer_field]))
        options: tuple[str, ...] | None = None
        if options_field is not None:
            options = tuple(str(option) for option in item[options_field])
            if answer_index_base is not None:
                answer = str(int(answer) - answer_index_base + 1)
        samples.append(Sample(question=question, answer=answer, options=options))

    return samples_to_dataset(samples)
