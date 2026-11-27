from dataclasses import replace
from typing import Callable, Optional

from tqdm import tqdm

from ..benchmarks.benchmark import Benchmark
from ..benchmarks.names import sanitize_modulation_name, variant_seed
from ..benchmarks.sample import Sample, samples_to_dataset


TextFn = Callable[[str], str]
SampleFn = Callable[[Sample, int], Sample]
"""Transforms a whole sample. Receives the sample and its index in the benchmark."""


def _identity_text(text: str) -> str:
    return text


def _identity_sample(sample: Sample, index: int) -> Sample:
    return sample


def text_sample_fn(
    question_fn: Optional[TextFn] = None,
    options_fn: Optional[TextFn] = None,
    answer_fn: Optional[TextFn] = None,
) -> SampleFn:
    """Lift text functions to a sample function.

    ``options_fn`` is applied to the options header and to every option, but never
    to the option labels. It is a no-op for samples without options.
    """

    def apply(sample: Sample, index: int) -> Sample:
        if question_fn is not None:
            sample = replace(sample, question=question_fn(sample.question))
        if options_fn is not None and sample.options is not None:
            sample = replace(
                sample,
                options_header=options_fn(sample.options_header),
                options=tuple(options_fn(option) for option in sample.options),
            )
        if answer_fn is not None:
            sample = replace(sample, answer=answer_fn(sample.answer))
        return sample

    return apply


def compose_sample_fns(first: SampleFn, second: SampleFn) -> SampleFn:
    """Return a sample function applying ``first`` and then ``second``."""
    return lambda sample, index: second(first(sample, index), index)


class Modulation:
    """Transforms a benchmark's samples and system prompt.

    Text functions (``question_fn``, ``options_fn``, ``answer_fn``) are applied to
    the respective fields first; ``sample_fn`` is applied afterwards and can change
    several fields consistently, e.g. permute options and remap the answer.

    ``seed`` is the seed the functions were built with. It is stored with the
    modulated benchmark so that variants created with different seeds can coexist.
    """

    def __init__(
        self,
        name: str,
        question_fn: Optional[TextFn] = None,
        answer_fn: Optional[TextFn] = None,
        system_fn: Optional[TextFn] = None,
        category: str = "other",
        _check_name: bool = True,
        *,
        seed: int,
        options_fn: Optional[TextFn] = None,
        sample_fn: Optional[SampleFn] = None,
    ) -> None:
        if _check_name:
            if len(set("\\/:*?\"<>|").intersection(name)) > 0:
                raise ValueError(f"Modulation name needs to be directory-friendly, but got '{name}'.")
            if "_" in name:
                raise ValueError(f"Modulation name cannot contain '_', but got '{name}'.")

        self.name = name
        self.seed = seed
        self.category = category
        self.system_fn = _identity_text if system_fn is None else system_fn
        self.sample_fn = compose_sample_fns(
            text_sample_fn(question_fn, options_fn, answer_fn),
            _identity_sample if sample_fn is None else sample_fn,
        )

    def __call__(self, benchmark: Benchmark, show_tqdm: bool = False) -> Benchmark:
        if benchmark.modulation != "plain" and benchmark.seed != self.seed:
            raise ValueError(
                f"Cannot apply modulation '{self.name}' with seed {self.seed} to benchmark "
                f"variant '{benchmark.name}/{benchmark.modulation}' with seed {benchmark.seed}."
            )

        # create transformed system prompt
        new_system_prompt = self.system_fn(benchmark.system_prompt)

        # create transformed dataset
        iter_ = (
            tqdm(benchmark, desc=f"Applying {self.name} to {benchmark.name}", ncols=100)
            if show_tqdm
            else benchmark
        )
        samples = [self.sample_fn(sample, index) for index, sample in enumerate(iter_)]

        # update modulation list
        new_modulation = sanitize_modulation_name(self.name, benchmark.modulation)

        return Benchmark(
            benchmark.name,
            samples_to_dataset(samples),
            new_system_prompt,
            benchmark.comparison_type,
            benchmark.llm_judge,
            benchmark.answer_extraction,
            new_modulation,
            seed=variant_seed(new_modulation, self.seed),
        )

    def __mul__(self, o) -> "Modulation":
        """
        Concatenates two modulations such that the following holds::

            mod1(mod2(bm)) = (mod1*mod2)(bm)

        Note that the modulation names are concatenated in reverse order::

            (mod1*mod2).name = "mod2_mod1"

        The goal is to make the names more readable to the lay-person: 'First apply mod2, then mod1'.
        """
        if o == 1:
            return self

        if not isinstance(o, Modulation):
            raise NotImplementedError()

        first, second = o, self
        if first.seed != second.seed:
            raise ValueError(
                f"Cannot compose modulations with different seeds: "
                f"'{first.name}' ({first.seed}) and '{second.name}' ({second.seed})."
            )

        def system_fn(text: str) -> str:
            return second.system_fn(first.system_fn(text))

        return Modulation(
            sanitize_modulation_name(second.name, first.name),
            system_fn=system_fn,
            category="mix",
            _check_name=False,
            seed=second.seed,
            sample_fn=compose_sample_fns(first.sample_fn, second.sample_fn),
        )

    def __rmul__(self, o) -> "Modulation":
        if o == 1:
            return self

        raise NotImplementedError()

    @staticmethod
    def PLAIN(seed: int) -> "Modulation":
        return Modulation("plain", category="plain", seed=seed)
