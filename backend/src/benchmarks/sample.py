"""Structured benchmark samples and their rendering into model prompts."""

import json
import re
from dataclasses import dataclass
from typing import Any

from datasets import Dataset, Features, Sequence, Value

from ..evaluation.answers import (
    ExpectedAnswerFormat,
    format_option_label,
    infer_expected_format,
)


DEFAULT_OPTIONS_HEADER = "Options:"
SAMPLE_FEATURES = Features(
    {
        "question": Value("string"),
        "answer": Value("string"),
        "options": Sequence(Value("string")),
        "options_header": Value("string"),
    }
)
REQUIRED_COLUMNS = {"question", "answer"}

_OPTIONS_BLOCK_PATTERN = re.compile(r"\n\n([^\n]*)\n(?=\[\[1\]\] )")
_OPTION_SPLIT_PATTERN = re.compile(r"\n(?=\[\[\d+\]\] )")
_OPTION_PATTERN = re.compile(r"\[\[(\d+)\]\] (.*)", re.DOTALL)


@dataclass(frozen=True)
class Sample:
    """One benchmark item.

    Multiple-choice samples keep their options separate from the question, so
    modulations can transform them without parsing the prompt. ``answer`` is the
    one-based index of the correct option for multiple-choice samples.
    """

    question: str
    answer: str
    options: tuple[str, ...] | None = None
    options_header: str = DEFAULT_OPTIONS_HEADER

    @property
    def answer_format(self) -> ExpectedAnswerFormat:
        if self.options is not None:
            return "option"
        return infer_expected_format(self.answer)

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> "Sample":
        options = row.get("options")
        header = row.get("options_header")
        return cls(
            question=row["question"],
            answer=row["answer"],
            options=None if options is None else tuple(options),
            options_header=DEFAULT_OPTIONS_HEADER if header is None else header,
        )

    def to_row(self) -> dict[str, Any]:
        is_multichoice = self.options is not None
        return {
            "question": self.question,
            "answer": self.answer,
            "options": list(self.options) if self.options is not None else None,
            "options_header": self.options_header if is_multichoice else None,
        }


def samples_to_dataset(samples: list[Sample]) -> Dataset:
    rows = [sample.to_row() for sample in samples]
    return Dataset.from_dict(
        {column: [row[column] for row in rows] for column in SAMPLE_FEATURES},
        features=SAMPLE_FEATURES,
    )


def format_multichoice_options(options: tuple[str, ...] | list[str]) -> str:
    """Format answer options with the one-based labels shown to a model."""
    return "\n".join(
        f"{format_option_label(index)} {option}" for index, option in enumerate(options, 1)
    )


def render_prompt(sample: Sample) -> str:
    """Render a sample into the user prompt sent to a model."""
    if sample.options is None:
        return sample.question
    return (
        f"{sample.question}\n\n{sample.options_header}\n"
        f"{format_multichoice_options(sample.options)}"
    )


def parse_rendered_prompt(prompt: str) -> tuple[str, str, tuple[str, ...]] | None:
    """Split a prompt produced by ``render_prompt`` into question, header and options.

    Returns ``None`` if the prompt cannot be split such that rendering the parts
    reproduces it exactly. Only meant for migrating legacy flattened prompts.
    """
    matches = list(_OPTIONS_BLOCK_PATTERN.finditer(prompt))
    if not matches:
        return None
    block_match = matches[-1]
    question = prompt[: block_match.start()]
    header = block_match.group(1)

    options: list[str] = []
    for expected_index, line in enumerate(
        _OPTION_SPLIT_PATTERN.split(prompt[block_match.end() :]), start=1
    ):
        option_match = _OPTION_PATTERN.fullmatch(line)
        if option_match is None or int(option_match.group(1)) != expected_index:
            return None
        options.append(option_match.group(2))

    sample = Sample(question, "", tuple(options), header)
    if render_prompt(sample) != prompt:
        return None
    return question, header, tuple(options)


def options_to_json(options: tuple[str, ...] | None) -> str | None:
    return None if options is None else json.dumps(list(options), ensure_ascii=False)


def options_from_json(raw: str | None) -> tuple[str, ...] | None:
    return None if raw is None else tuple(json.loads(raw))
