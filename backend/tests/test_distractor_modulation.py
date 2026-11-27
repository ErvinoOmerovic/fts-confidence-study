from datasets import Dataset

from src import Benchmark
from src.benchmarks.sample import Sample, samples_to_dataset
from src.modulations import MODULATIONS
from src.modulations.modulation_functions.distractor import DISTRACTOR_SENTENCES

QUESTION = (
    "Janet has 16 apples. She gives three to her neighbour every morning. "
    "How many apples remain after five days?"
)


def make_benchmark(question: str, answer: str) -> Benchmark:
    return Benchmark(
        "toy",
        Dataset.from_dict({"question": [question], "answer": [answer]}),
        "system",
    )


def test_distractor_is_registered_with_category():
    assert "distractor" in MODULATIONS
    assert MODULATIONS["distractor"].category == "cognitive"


def test_distractor_inserts_pool_sentences_and_keeps_original_text():
    modulated = MODULATIONS["distractor"](make_benchmark(QUESTION, "1"))

    question, answer = modulated[0].question, modulated[0].answer
    assert answer == "1"
    assert modulated.system_prompt == "system"
    for sentence in QUESTION.split(". "):
        assert sentence.rstrip(".") in question
    inserted = [s for s in DISTRACTOR_SENTENCES if s in question]
    assert len(inserted) == 2


def test_distractor_is_deterministic():
    first = MODULATIONS["distractor"](make_benchmark(QUESTION, "1"))
    second = MODULATIONS["distractor"](make_benchmark(QUESTION, "1"))

    assert first[0] == second[0]


def test_distractor_keeps_options_untouched():
    sample = Sample(question="What is 2 + 2?", answer="2", options=("3", "4"))
    benchmark = Benchmark("toy", samples_to_dataset([sample]), "system")

    modulated = MODULATIONS["distractor"](benchmark)[0]

    assert modulated.options == sample.options
    assert modulated.options_header == sample.options_header
    assert modulated.answer == "2"
