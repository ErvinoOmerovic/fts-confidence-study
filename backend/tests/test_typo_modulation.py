import importlib
import re

from datasets import Dataset

from src import Benchmark
from src.benchmarks.sample import Sample, samples_to_dataset
from src.modulations import MODULATIONS

typos_module = importlib.import_module("src.modulations.modulation_functions.typos")

QUESTION = (
    "Janet has 16 apples and gives three to her neighbour every morning. "
    "How many apples remain after five days?"
)


def make_benchmark(question: str, answer: str) -> Benchmark:
    return Benchmark(
        "toy",
        Dataset.from_dict({"question": [question], "answer": [answer]}),
        "system",
    )


def test_typos_is_registered_with_category():
    assert "typos" in MODULATIONS
    assert MODULATIONS["typos"].category == "structure"


def test_typos_changes_question_but_not_answer_or_system():
    modulated = MODULATIONS["typos"](make_benchmark(QUESTION, "1"))

    question, answer = modulated[0].question, modulated[0].answer
    assert question != QUESTION
    assert answer == "1"
    assert modulated.system_prompt == "system"


def test_typos_is_deterministic():
    first = MODULATIONS["typos"](make_benchmark(QUESTION, "1"))
    second = MODULATIONS["typos"](make_benchmark(QUESTION, "1"))

    assert first[0] == second[0]


def test_typos_keeps_numbers_intact():
    modulated = MODULATIONS["typos"](make_benchmark(QUESTION, "1"))

    assert re.findall(r"\d+", modulated[0].question) == re.findall(r"\d+", QUESTION)


def make_multichoice_benchmark(sample: Sample) -> Benchmark:
    return Benchmark("toy", samples_to_dataset([sample]), "system")


MULTICHOICE = Sample(
    question="Which of the following animals is the largest mammal living on land today?",
    answer="2",
    options=("elephant", "giraffe", "rhinoceros", "hippopotamus", "42"),
)


def prompt_words(sample: Sample) -> list[str]:
    assert sample.options is not None
    return [
        word
        for text in (sample.question, sample.options_header, *sample.options)
        for word in text.split()
    ]


def test_typos_spread_rate_over_whole_prompt():
    modulated = typos_module.typos(MULTICHOICE, 0, rate=0.15, seed=0)

    before, after = prompt_words(MULTICHOICE), prompt_words(modulated)
    eligible = [word for word in before if word.strip(":?").isalpha() and len(word.strip(":?")) >= 4]
    changed = [pair for pair in zip(before, after) if pair[0] != pair[1]]
    assert len(after) == len(before)
    # one shared budget instead of at least one typo per option and header
    assert len(changed) == round(0.15 * len(eligible))
    assert modulated.options is not None
    assert modulated.options[4] == "42"
    assert modulated.answer == "2"


def test_typos_can_hit_options_and_header():
    typos = typos_module.typos
    modulated = [typos(MULTICHOICE, 0, rate=0.15, seed=seed) for seed in range(200)]

    assert any(sample.options_header != MULTICHOICE.options_header for sample in modulated)
    assert any(sample.options != MULTICHOICE.options for sample in modulated)
    assert all(sample.answer == MULTICHOICE.answer for sample in modulated)


def test_typos_depend_on_content_not_on_sample_index():
    typos = typos_module.typos

    assert typos(MULTICHOICE, 0, rate=0.15, seed=0) == typos(MULTICHOICE, 7, rate=0.15, seed=0)


def test_typos_keeps_word_count():
    modulated = MODULATIONS["typos"](make_benchmark(QUESTION, "1"))

    assert len(modulated[0].question.split()) == len(QUESTION.split())


def test_typos_hits_expected_share_of_words():
    question = (
        "Janet's ducks lay 16 eggs per day. She eats three for breakfast every "
        "morning and bakes muffins for her friends every day with four. She "
        "sells the remainder at the market daily for $2 per fresh duck egg. "
        "How much in dollars does she make every day at the market?"
    )
    modulated = typos_module.typos(Sample(question, "18"), 0, rate=0.15, seed=0)

    eligible = [
        word
        for word in question.split()
        if word.strip(".,?!$'").isalpha() and len(word.strip(".,?!$'")) >= 4
    ]
    changed = [
        (before, after)
        for before, after in zip(question.split(), modulated.question.split())
        if before != after
    ]
    assert len(changed) == max(1, round(0.15 * len(eligible)))


def test_typos_leaves_questions_without_long_words_unchanged():
    modulated = MODULATIONS["typos"](make_benchmark("Is it so?", "yes"))

    assert (modulated[0].question, modulated[0].answer) == ("Is it so?", "yes")
