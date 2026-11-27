import random
from dataclasses import replace

from ...benchmarks.sample import Sample


def shuffle_options(sample: Sample, index: int, *, seed: int) -> Sample:
    """Permute multiple-choice options deterministically and remap the answer (ABCD, ICML 2026)."""
    if sample.options is None:
        return sample

    order = list(range(len(sample.options)))
    random.Random(f"{seed}:{index}").shuffle(order)

    return replace(
        sample,
        options=tuple(sample.options[position] for position in order),
        answer=str(order.index(int(sample.answer) - 1) + 1),
    )
