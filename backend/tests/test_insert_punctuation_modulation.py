from src import Benchmark
from src.benchmarks.sample import Sample, samples_to_dataset
from src.modulations import MODULATIONS
from src.modulations.modulation_functions import insert_punctuation

SAMPLE = Sample(
    question="The quick brown fox jumps over the lazy dog near the river bank",
    answer="1",
    options=("big brown bear", "cat", "small grey mouse"),
)


def make_benchmark(sample: Sample) -> Benchmark:
    return Benchmark("toy", samples_to_dataset([sample]), "system")


def without_punctuation(text: str) -> str:
    return " ".join(word for word in text.split() if word not in {".", ",", "!", "?", ";", ":"})


def test_insert_punctuation_is_deterministic():
    first = MODULATIONS["insert-punctuation-50"](make_benchmark(SAMPLE))
    second = MODULATIONS["insert-punctuation-50"](make_benchmark(SAMPLE))

    assert first[0] == second[0]
    assert first[0] != SAMPLE


def test_insert_punctuation_spreads_over_whole_prompt():
    modulated = insert_punctuation(SAMPLE, 0, probability=0.5, seed=0)

    question_boundaries, option_boundaries = 12, 4
    inserted = sum(
        len(text.split()) - len(without_punctuation(text).split())
        for text in (modulated.question, *(modulated.options or ()))
    )
    assert inserted == int(0.5 * (question_boundaries + option_boundaries))
    assert without_punctuation(modulated.question) == SAMPLE.question
    assert tuple(without_punctuation(option) for option in modulated.options or ()) == SAMPLE.options
    assert modulated.answer == SAMPLE.answer


def test_insert_punctuation_reaches_options_but_not_single_words():
    modulated = [insert_punctuation(SAMPLE, 0, probability=0.5, seed=seed) for seed in range(200)]

    assert any(sample.options != SAMPLE.options for sample in modulated)
    assert all(sample.options is not None and sample.options[1] == "cat" for sample in modulated)
    assert all(sample.options_header == SAMPLE.options_header for sample in modulated)


def test_insert_punctuation_keeps_free_text_answer():
    sample = Sample("Janet has sixteen apples left today", "sixteen apples left")

    assert insert_punctuation(sample, 0, probability=1.0, seed=0).answer == "sixteen apples left"
