from src import Benchmark
from src.benchmarks.sample import Sample, samples_to_dataset
from src.modulations import MODULATIONS, Modulation

MC_SAMPLE = Sample(
    question="What is 2 + 2?",
    answer="2",
    options=("3", "4", "5", "22"),
)


def make_benchmark(*samples: Sample) -> Benchmark:
    return Benchmark("toy", samples_to_dataset(list(samples)), "system")


def correct_option(sample: Sample) -> str:
    assert sample.options is not None
    return sample.options[int(sample.answer) - 1]


def test_option_shuffle_is_registered():
    assert "optionshuffle" in MODULATIONS
    assert MODULATIONS["optionshuffle"].category == "structure"


def test_option_shuffle_permutes_options_and_remaps_answer():
    sample = MODULATIONS["optionshuffle"](make_benchmark(MC_SAMPLE))[0]

    assert sample.question == MC_SAMPLE.question
    assert sample.options_header == MC_SAMPLE.options_header
    assert sample.options is not None
    assert sorted(sample.options) == sorted(MC_SAMPLE.options or ())
    assert correct_option(sample) == "4"


def test_option_shuffle_changes_option_order():
    sample = MODULATIONS["optionshuffle"](make_benchmark(MC_SAMPLE))[0]

    assert sample.options != MC_SAMPLE.options


def test_option_shuffle_is_deterministic():
    first = MODULATIONS["optionshuffle"](make_benchmark(MC_SAMPLE))
    second = MODULATIONS["optionshuffle"](make_benchmark(MC_SAMPLE))

    assert first[0] == second[0]


def test_option_shuffle_seeds_by_sample_position_not_text():
    """A previous text modulation (e.g. translation) must not change the permutation."""
    prefixed = Modulation(
        "prefixed",
        question_fn=lambda text: f"Translated: {text}",
        options_fn=lambda text: f"~{text}",
        seed=0,
    )
    plain = MODULATIONS["optionshuffle"](make_benchmark(MC_SAMPLE))[0]
    translated = (MODULATIONS["optionshuffle"] * prefixed)(make_benchmark(MC_SAMPLE))[0]

    assert translated.answer == plain.answer
    assert translated.options == tuple(f"~{option}" for option in plain.options or ())
    assert translated.options_header == "~Options:"


def test_option_shuffle_keeps_free_form_questions_unchanged():
    sample = Sample(question="How many legs does a spider have?", answer="8")

    assert MODULATIONS["optionshuffle"](make_benchmark(sample))[0] == sample
