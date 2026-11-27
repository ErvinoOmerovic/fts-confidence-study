import random
import re
from typing import Callable

from ...benchmarks.sample import Sample
from ..sample_segments import edit_prompt_matches, prompt_rng


KEYBOARD_ROWS = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
# a whitespace-delimited token consisting of a word with at least four letters,
# optionally surrounded by punctuation
TYPO_WORD_PATTERN = re.compile(r"(?<!\S)([^\w\s]*)([A-Za-z]{4,})([^\w\s]*)(?!\S)")
TYPO_RATE = 0.15


def _keyboard_neighbors() -> dict[str, str]:
    neighbors: dict[str, str] = {}
    for row_index, row in enumerate(KEYBOARD_ROWS):
        for column, letter in enumerate(row):
            adjacent = row[max(column - 1, 0) : column] + row[column + 1 : column + 2]
            for other_index in (row_index - 1, row_index + 1):
                if 0 <= other_index < len(KEYBOARD_ROWS):
                    other_row = KEYBOARD_ROWS[other_index]
                    adjacent += other_row[column : column + 1]
            neighbors[letter] = adjacent
    return neighbors


KEYBOARD_NEIGHBORS = _keyboard_neighbors()


def _make_typo(word: str, rng: random.Random) -> str:
    index = rng.randrange(1, len(word) - 1)
    letter = word[index].lower()
    operation = rng.choice(("substitute", "transpose", "delete", "insert"))

    if operation == "substitute" and KEYBOARD_NEIGHBORS.get(letter):
        return word[:index] + rng.choice(KEYBOARD_NEIGHBORS[letter]) + word[index + 1 :]
    if operation == "transpose":
        return word[:index] + word[index + 1] + word[index] + word[index + 2 :]
    if operation == "delete":
        return word[:index] + word[index + 1 :]
    if KEYBOARD_NEIGHBORS.get(letter):
        return word[: index + 1] + rng.choice(KEYBOARD_NEIGHBORS[letter]) + word[index + 1 :]
    return word[:index] + word[index + 1] + word[index] + word[index + 2 :]


def _typo_count_fn(rate: float) -> Callable[[int], int]:
    def _typo_count(eligible: int) -> int:
        return max(0, round(rate * eligible))
    
    return _typo_count


def _typo_match(match: re.Match[str], rng: random.Random) -> str:
    head, word, tail = match.groups()
    return head + _make_typo(word, rng) + tail


def typos(sample: Sample, index: int, rate: float, *, seed: int) -> Sample:
    """Introduce keyboard-layout typos into ~15% of the prompt's words (MulTypo, ACL 2026).

    The words are drawn from the question, the options header and the options
    together, so the rate applies to the whole prompt. The answer is never changed.
    """
    return edit_prompt_matches(
        sample, TYPO_WORD_PATTERN, _typo_count_fn(rate), _typo_match, prompt_rng(sample, seed)
    )
