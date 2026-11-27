"""Address the text parts of a sample as named segments.

Sample-wise modulations use these helpers to treat the question, the options header
and the options as one prompt (e.g. to spread edits over all of them) and to write
the transformed parts back without touching option labels or the answer index.
"""

import random
import re
from dataclasses import replace
from typing import Callable

from ..benchmarks.sample import Sample


QUESTION_SEGMENT = "question"
OPTIONS_HEADER_SEGMENT = "options_header"
OPTION_SEGMENT_PREFIX = "option-"
ANSWER_SEGMENT = "answer"

MatchEdit = Callable[[re.Match[str], random.Random], str]
"""Returns the replacement for a matched span."""
EditCount = Callable[[int], int]
"""Returns how many of the given number of candidates to edit."""


def option_segment(position: int) -> str:
    """Segment id of the option at the one-based ``position``."""
    return f"{OPTION_SEGMENT_PREFIX}{position}"


def prompt_segments(sample: Sample) -> dict[str, str]:
    """Return the parts of the sample shown to a model, in prompt order.

    These are the question and, for multiple-choice samples, the options header and
    the options (without labels). The answer is not part of the prompt.
    """
    segments = {QUESTION_SEGMENT: sample.question}
    if sample.options is not None:
        segments[OPTIONS_HEADER_SEGMENT] = sample.options_header
        for position, option in enumerate(sample.options, start=1):
            segments[option_segment(position)] = option
    return segments


def replace_segments(sample: Sample, segments: dict[str, str]) -> Sample:
    """Return the sample with the given segments replaced; missing segments are kept."""
    options = sample.options
    if options is not None:
        options = tuple(
            segments.get(option_segment(position), option)
            for position, option in enumerate(options, start=1)
        )
    return replace(
        sample,
        question=segments.get(QUESTION_SEGMENT, sample.question),
        options_header=segments.get(OPTIONS_HEADER_SEGMENT, sample.options_header),
        options=options,
        answer=segments.get(ANSWER_SEGMENT, sample.answer),
    )


def edit_prompt_matches(
    sample: Sample,
    pattern: re.Pattern[str],
    count: EditCount,
    edit: MatchEdit,
    rng: random.Random,
) -> Sample:
    """Edit randomly chosen matches of ``pattern`` across the whole prompt.

    All non-overlapping matches in the question, options header and options form one
    pool, so ``count`` refers to the prompt as a whole rather than to each part.
    Chosen matches are edited in prompt order and replaced by ``edit``'s result.
    """
    segments = prompt_segments(sample)
    candidates = [
        (segment_id, match)
        for segment_id, text in segments.items()
        for match in pattern.finditer(text)
    ]
    if not candidates:
        return sample

    chosen = sorted(rng.sample(range(len(candidates)), min(len(candidates), count(len(candidates)))))
    replacements: dict[str, list[tuple[re.Match[str], str]]] = {}
    for index in chosen:
        segment_id, match = candidates[index]
        replacements.setdefault(segment_id, []).append((match, edit(match, rng)))

    edited: dict[str, str] = {}
    for segment_id, segment_replacements in replacements.items():
        text = segments[segment_id]
        # splice from back to front so earlier match positions stay valid
        for match, replacement in reversed(segment_replacements):
            text = text[: match.start()] + replacement + text[match.end() :]
        edited[segment_id] = text

    return replace_segments(sample, edited)


def prompt_rng(sample: Sample, seed: int) -> random.Random:
    """Random generator determined by ``seed`` and the sample's prompt content."""
    content = "\x00".join(prompt_segments(sample).values())
    return random.Random(f"{seed}:{content}")
