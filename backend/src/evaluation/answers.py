from dataclasses import dataclass
import re
from typing import Literal


AnswerExtraction = Literal["none", "last_line", "whole"]
ExpectedAnswerFormat = Literal["option", "number", "free_text"]

BRACKETED_INTEGER_RE = re.compile(r"\[\[\s*(-?\d+)\s*\]\]")
EMPTY_BRACKETS_RE = re.compile(r"^\[\[\s*\]\]$")
NUMBER_RE = re.compile(r"[-+]?(?:(?:\d+(?:,(?:\\!)?\d{3})*)|\d+)(?:\.\d+)?")


def format_option_label(index: int | str) -> str:
    """Format a one-based option index as the label models are asked to answer with."""
    return f"[[{index}]]"


@dataclass(frozen=True)
class AnswerExtractionResult:
    answer: str | None
    error: str | None = None


def compare_answers(
    reference: str,
    candidate: str,
    *,
    comparison_type: Literal["equals", "contains"],
    answer_extraction: AnswerExtraction = "none",
    expected_format: ExpectedAnswerFormat | None = None,
) -> bool:
    """Compare a reference answer to a model response.

    Multiple-choice references are stored as the bare option index (e.g. ``"2"``),
    while models answer with the option label (e.g. ``"[[2]]"``). If
    ``expected_format`` is not given, it is inferred from the reference.
    """
    if expected_format is None:
        expected_format = infer_expected_format(reference)

    if answer_extraction == "none":
        if expected_format == "option":
            reference = format_option_label(normalize_answer(reference, "option"))
        match comparison_type:
            case "equals":
                return reference.strip() == candidate.strip()
            case "contains":
                return reference in candidate

    extracted = extract_answer(
        candidate,
        expected_format=expected_format,
        answer_extraction=answer_extraction,
    )
    if extracted.answer is None:
        return False

    normalized_reference = normalize_answer(reference, expected_format)
    normalized_candidate = normalize_answer(extracted.answer, expected_format)
    match comparison_type:
        case "equals":
            return normalized_reference == normalized_candidate
        case "contains":
            return normalized_reference in normalized_candidate


def extract_answer(
    prediction: str,
    *,
    expected_format: ExpectedAnswerFormat,
    answer_extraction: AnswerExtraction,
) -> AnswerExtractionResult:
    prediction = prediction.strip()
    if len(prediction) == 0:
        return AnswerExtractionResult(None, "empty_response")

    answer: str | None
    match answer_extraction:
        case "none":
            answer = prediction
        case "last_line":
            line = _last_non_empty_line(prediction)

            if line is None:
                # this will never happen because prediction is already stripped
                return AnswerExtractionResult(None, "empty_response")

            answer = _extract_from_text(line, expected_format)
        case "whole":
            answer = _extract_from_text(prediction, expected_format)

    if answer is None:
        return AnswerExtractionResult(None, "no_final_answer")

    return AnswerExtractionResult(answer)


def normalize_answer(answer: str, expected_format: ExpectedAnswerFormat) -> str:
    stripped = answer.strip()
    match expected_format:
        case "option":
            match = BRACKETED_INTEGER_RE.findall(stripped)
            if len(match) == 0:
                return stripped

            # choose last match in answer (expression captures only the option index)
            return match[-1]
        case "number":
            match = NUMBER_RE.findall(stripped)
            if len(match) == 0:
                return stripped

            # choose last match in answer
            ans = match[-1]

            # remove digit group separator
            ans = ans.replace(",", "").replace("\\!", "")

            # keep track of ones digit (ones digit must never be stripped)
            i_ones = len(ans) - 1

            # remove trailing zeroes and possibly leftover decimal point
            if "." in ans:
                i_ones = ans.index(".") - 1
                ans = ans.rstrip("0").rstrip(".")

            # remove leading zeroes except ones digit
            ans = ans[:i_ones].lstrip("0") + ans[i_ones:] 

            return ans
        case "free_text":
            return stripped


def infer_expected_format(truth: str) -> ExpectedAnswerFormat:
    stripped = truth.strip()
    if BRACKETED_INTEGER_RE.fullmatch(stripped):
        return "option"
    if NUMBER_RE.fullmatch(stripped):
        return "number"
    return "free_text"


def _last_non_empty_line(text: str) -> str | None:
    for line in reversed(text.splitlines()):
        stripped = line.strip()
        if stripped:
            return stripped
    return None


def _extract_from_text(text: str, expected_format: ExpectedAnswerFormat) -> str | None:
    # options must be answered with a label; a bare number does not count
    if expected_format == "option":
        matches = BRACKETED_INTEGER_RE.findall(text)
        return matches[-1] if matches else None

    # normalize text to specified format
    normalized = normalize_answer(text, expected_format)

    # check if format is satisfied
    if _matches_expected_format(normalized, expected_format):
        return normalized
    return None


def _matches_expected_format(text: str, expected_format: ExpectedAnswerFormat) -> bool:
    match expected_format:
        case "option":
            return text.isdigit()
        case "number":
            return NUMBER_RE.fullmatch(text) is not None
        case "free_text":
            return text != ""
