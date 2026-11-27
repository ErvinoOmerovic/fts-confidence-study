import random
import re

from src.benchmarks.sample import Sample
from src.modulations.sample_segments import (
    edit_prompt_matches,
    prompt_rng,
    prompt_segments,
    replace_segments,
)

MULTICHOICE = Sample("Pick one", "2", ("alpha", "beta"), "Choices:")


def test_prompt_segments_list_prompt_parts_in_order():
    assert prompt_segments(MULTICHOICE) == {
        "question": "Pick one",
        "options_header": "Choices:",
        "option-1": "alpha",
        "option-2": "beta",
    }
    assert prompt_segments(Sample("Free text?", "42")) == {"question": "Free text?"}


def test_replace_segments_keeps_missing_segments():
    replaced = replace_segments(MULTICHOICE, {"option-2": "BETA", "answer": "1"})

    assert replaced == Sample("Pick one", "1", ("alpha", "BETA"), "Choices:")


def test_edit_prompt_matches_pools_matches_over_all_segments():
    edited = edit_prompt_matches(
        MULTICHOICE,
        re.compile(r"[a-z]+"),
        lambda count: count,
        lambda match, rng: match.group(0).upper(),
        random.Random(0),
    )

    assert edited == Sample("PICK ONE", "2", ("ALPHA", "BETA"), "CHOICES:")


def test_edit_prompt_matches_respects_count():
    edited = edit_prompt_matches(
        MULTICHOICE,
        re.compile(r"[a-z]+"),
        lambda count: 2,
        lambda match, rng: "x",
        random.Random(0),
    )

    assert sum(
        before != after
        for before, after in zip(prompt_segments(MULTICHOICE).values(), prompt_segments(edited).values())
    ) <= 2
    assert "".join(prompt_segments(edited).values()).count("x") == 2


def test_prompt_rng_depends_on_seed_and_content():
    def draw(sample: Sample, seed: int) -> float:
        return prompt_rng(sample, seed).random()

    assert draw(MULTICHOICE, 0) == draw(MULTICHOICE, 0)
    assert draw(MULTICHOICE, 0) != draw(MULTICHOICE, 1)
    assert draw(MULTICHOICE, 0) != draw(replace_segments(MULTICHOICE, {"option-1": "gamma"}), 0)
