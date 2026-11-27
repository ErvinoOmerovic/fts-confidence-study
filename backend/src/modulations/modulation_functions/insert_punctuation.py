# The idea of this augmentation came from "ArithmAttack: Evaluating Robustness of LLMs to Noisy Context in Math Problem Solving" by Abedin et al.
# They don't provide an implementation and refer to "AEDA: An Easier Data Augmentation Technique for Text Classification" by Karimi et al.
# Their implementation counts everything that's separated by a space as a word. We worry this definition is too broad,
# especially on mathematics benchmarks (e.g. "p = (1, 2, 5, 4)(2, 3)") and doesn't constitute an orthogonal modulation,
# so this is an adaptation with tighter constraints on word separation.
# Specifically, a space only counts as a word boundary if there are at least two letters on either side, and
# consecutive spaces are treated as one.


import random
import re
from functools import partial

from ...benchmarks.sample import Sample
from ..sample_segments import edit_prompt_matches, prompt_rng


WORD_BOUNDARY_PATTERN = re.compile(r"[a-zA-Z]{2}\s+(?=[a-zA-Z]{2})")
PUNCTUATIONS = [".", ",", "!", "?", ";", ":"]


def _boundary_count(boundaries: int, probability: float) -> int:
    return int(min(boundaries, probability * boundaries))


def _punctuate_boundary(match: re.Match[str], rng: random.Random) -> str:
    return f"{match.group(0)}{rng.choice(PUNCTUATIONS)} "


def insert_punctuation(
    sample: Sample, index: int, probability: float, *, seed: int
) -> Sample:
    """Insert punctuation marks at a ``probability`` share of the prompt's word boundaries.

    The boundaries are drawn from the question, the options header and the options
    together. The answer is never changed.
    """
    return edit_prompt_matches(
        sample,
        WORD_BOUNDARY_PATTERN,
        partial(_boundary_count, probability=probability),
        _punctuate_boundary,
        prompt_rng(sample, seed),
    )
