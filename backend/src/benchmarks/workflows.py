"""Application workflows for custom modulation definitions and variants."""

from collections.abc import Sequence

import src
from src.evaluation.paths import EvaluationPaths
from src.evaluation.run_catalog import discover_run_options
from src.benchmarks.names import DEFAULT_SEED, variant_seed
from src.modulations import (
    MODULATIONS,
    create_text_modulation_definition,
    load_modulations,
    modulation_definition_details,
)


def create_modulation_definition(
    *, name: str, system_text: str, overwrite: bool = False
) -> dict:
    definition = create_text_modulation_definition(
        name=name, system_text=system_text, overwrite=overwrite
    )
    return {
        "definition": {**definition, "custom": True},
        "modulation_definitions": sorted(MODULATIONS),
        "modulation_definition_details": modulation_definition_details(),
    }


def create_modulation_variants(
    *,
    benchmarks: list[str],
    steps: list[str],
    overwrite: bool = False,
    seeds: Sequence[int] = (DEFAULT_SEED,),
    paths: EvaluationPaths,
) -> dict:
    """
    Creates the variant composed of `steps` for every benchmark and seed.

    Every seed creates its own variant; plain variants only exist for the default seed.
    """
    normalized_steps = [step.strip() for step in steps if step.strip()]
    if not normalized_steps:
        raise ValueError("Select at least one modulation step.")
    if not seeds:
        raise ValueError("Select at least one seed.")

    variant_name = "_".join(normalized_steps)
    modulations_by_seed = {
        seed: load_modulations(seed)
        for seed in dict.fromkeys(variant_seed(variant_name, seed) for seed in seeds)
    }
    unknown_steps = sorted(
        set(normalized_steps).difference(next(iter(modulations_by_seed.values())))
    )
    if unknown_steps:
        raise ValueError(f"Unknown modulation step(s): {', '.join(unknown_steps)}.")

    available = discover_run_options(paths)["benchmarks"]
    for benchmark in benchmarks:
        if benchmark not in available:
            raise ValueError(f"Unknown benchmark '{benchmark}'.")
        if "plain" not in available[benchmark]:
            raise ValueError(
                f"Benchmark '{benchmark}' needs a plain variant before modulations can be created."
            )

    created: list[str] = []
    skipped: list[str] = []
    for benchmark in benchmarks:
        plain = src.Benchmark.Load(
            benchmark,
            paths.benchmark_path,
            "plain",
            prefer_latest=True,
        )
        for seed, modulations in modulations_by_seed.items():
            label = f"{benchmark}/{variant_name} (seed {seed})"
            if not overwrite and src.Benchmark.IsBenchmark(
                benchmark, paths.benchmark_path, variant_name, seed=seed
            ):
                skipped.append(label)
                continue

            variant = plain
            for step in normalized_steps:
                variant = modulations[step](variant, show_tqdm=False)
            variant.save(paths.benchmark_path)
            created.append(label)

    refreshed = discover_run_options(paths)
    return {
        "name": variant_name,
        "created": created,
        "skipped": skipped,
        "benchmarks": refreshed["benchmarks"],
        "seeds": refreshed["seeds"],
    }
