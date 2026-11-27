"""Benchmark-pair loading and sample payloads for chat comparison."""

from pathlib import Path

from src.benchmarks.benchmark import Benchmark
from src.benchmarks.sample import render_prompt

from .contracts import ChatSampleError


def load_pair(
    benchmark: str, modulation: str, seed: int, root: Path
) -> tuple[Benchmark, Benchmark]:
    try:
        plain = Benchmark.Load(benchmark, root, "plain", prefer_latest=True)
    except Exception as exc:
        raise ChatSampleError(404, f"Benchmark '{benchmark}' has no plain variant.") from exc
    try:
        modulated = Benchmark.Load(
            benchmark, root, modulation, seed=seed, prefer_latest=True
        )
    except Exception as exc:
        raise ChatSampleError(
            404,
            f"Benchmark variant '{benchmark}/{modulation}' with seed {seed} does not exist.",
        ) from exc
    if len(plain) == 0 or len(modulated) == 0:
        raise ChatSampleError(422, "Selected benchmark pair is empty.")
    return plain, modulated


def get_sample(
    *, benchmark: str, modulation: str, seed: int, index: int, root: Path
) -> dict:
    plain, modulated = load_pair(benchmark, modulation, seed, root)
    total = min(len(plain), len(modulated))
    if index < 0 or index >= total:
        raise ChatSampleError(
            404, f"Sample index {index} is outside the paired benchmark size {total}."
        )
    return _payload(benchmark, index, plain, modulated)


def list_samples(
    *,
    benchmark: str,
    modulation: str,
    seed: int,
    root: Path,
    limit: int,
    offset: int,
    search: str | None,
) -> list[dict]:
    plain, modulated = load_pair(benchmark, modulation, seed, root)
    search_normalized = search.lower().strip() if search else ""
    samples: list[dict] = []
    for index in range(offset, min(len(plain), len(modulated))):
        question = render_prompt(plain[index])
        if search_normalized and search_normalized not in question.lower():
            continue
        samples.append(_payload(benchmark, index, plain, modulated))
        if len(samples) >= limit:
            break
    return samples


def _payload(benchmark: str, index: int, plain: Benchmark, modulated: Benchmark) -> dict:
    plain_sample = plain[index]
    modulated_sample = modulated[index]
    return {
        "benchmark": benchmark,
        "index": index,
        "plain_question": render_prompt(plain_sample),
        "modulated_question": render_prompt(modulated_sample),
        "plain_answer": plain_sample.answer,
        "modulated_answer": modulated_sample.answer,
        "comparison_type": plain.comparison_type,
        "system_prompt_plain": plain.system_prompt,
        "system_prompt_modulated": modulated.system_prompt,
    }
