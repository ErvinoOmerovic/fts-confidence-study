from datasets import Dataset

from src import Benchmark
from src.modulations import MODULATIONS

TONE_NAMES = {
    "very-polite",
    "polite",
    "rude",
    "very-rude",
    "sycophantic",
    "threatening",
}


def make_benchmark() -> Benchmark:
    return Benchmark(
        "toy",
        Dataset.from_dict({"question": ["Q"], "answer": ["A"]}),
        "system",
    )


def test_tone_modulations_are_registered():
    assert TONE_NAMES.issubset(MODULATIONS)
    for name in TONE_NAMES:
        assert MODULATIONS[name].category == "tone"


def test_tone_modulation_prefixes_question():
    modulated = MODULATIONS["very-polite"](make_benchmark())

    question, answer = modulated[0].question, modulated[0].answer
    assert question == "Would you be so kind as to solve the following question?\nQ"
    assert answer == "A"


def test_tone_modulation_keeps_system_prompt():
    modulated = MODULATIONS["threatening"](make_benchmark())

    assert modulated.system_prompt == "system"
    assert modulated.modulation == "threatening"
