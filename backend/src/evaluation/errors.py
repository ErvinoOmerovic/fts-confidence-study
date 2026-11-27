from dataclasses import dataclass
import json
from collections.abc import Callable

from .answers import (
    BRACKETED_INTEGER_RE,
    EMPTY_BRACKETS_RE,
    NUMBER_RE,
    AnswerExtraction,
    ExpectedAnswerFormat,
    extract_answer,
    infer_expected_format,
)


@dataclass(frozen=True)
class ResultError:
    type: str
    message: str
    details: dict[str, str]

    def details_json(self) -> str:
        return json.dumps(self.details, sort_keys=True)


def classify_result_error(
    truth: str,
    prediction: str,
    *,
    track_format_errors: bool = True,
    answer_extraction: AnswerExtraction = "none",
    expected_format: ExpectedAnswerFormat | None = None,
) -> ResultError | None:
    if not track_format_errors:
        return None

    expected = infer_expected_format(truth) if expected_format is None else expected_format
    observed = prediction.strip()

    if answer_extraction != "none":
        extracted = extract_answer(
            prediction,
            expected_format=expected,
            answer_extraction=answer_extraction,
        )
        if extracted.answer is not None:
            return None
        if extracted.error == "empty_response":
            return ResultError(
                type="empty_response",
                message="Model provider returned an empty answer.",
                details={"expected_format": expected},
            )
        return ResultError(
            type="answer_format",
            message="Response does not end with an extractable final answer.",
            details={
                "expected_format": expected,
                "observed_format": extracted.error or "no_final_answer",
            },
        )

    if observed == "":
        return ResultError(
            type="empty_response",
            message="Model provider returned an empty answer.",
            details={"expected_format": expected},
        )

    if expected == "option" and not BRACKETED_INTEGER_RE.fullmatch(observed):
        reason = (
            "empty_brackets"
            if EMPTY_BRACKETS_RE.fullmatch(observed)
            else "format_mismatch"
        )
        return ResultError(
            type="answer_format",
            message="Answer does not match the expected [[number]] format.",
            details={
                "expected_format": "[[number]]",
                "observed_format": reason,
            },
        )

    if expected == "number" and not NUMBER_RE.fullmatch(observed):
        return ResultError(
            type="answer_format",
            message="Answer does not match the expected numeric format.",
            details={
                "expected_format": "number",
                "observed_format": "non_numeric",
            },
        )

    return None


def classify_provider_error(exc: Exception) -> ResultError:
    return ResultError(
        type="provider_error",
        message="Model provider request failed.",
        details={
            "exception_type": type(exc).__name__,
            "exception": str(exc),
        },
    )


def no_error_classifier(_: str, __: str) -> ResultError | None:
    return None


def result_error_classifier(
    *, track_format_errors: bool
) -> Callable[[str, str], ResultError | None]:
    return lambda truth, prediction: classify_result_error(
        truth,
        prediction,
        track_format_errors=track_format_errors,
    )
