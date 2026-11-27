"""Evaluation-run configuration and validation."""

from dataclasses import dataclass, field
import src
from src.benchmarks.names import DEFAULT_SEED, variant_seed
from src.database import get_run
from src.models import load_model_registry

from .paths import EvaluationPaths
from .run_catalog import discover_run_options

DEFAULT_PARALLEL_WORKERS = 5
MAX_PARALLEL_WORKERS = 50


@dataclass
class RunConfig:
    provider: str
    models: list[str]
    benchmarks: list[str]
    modulations: list[str]
    seeds: list[int] = field(default_factory=lambda: [DEFAULT_SEED])
    max_samples: int | None = None
    sample_start: int = 0
    sample_end: int | None = None
    track_format_errors: bool = True
    track_provider_errors: bool = True
    retry_result_ids: list[int] | None = None
    resume_run_id: int | None = None
    parallel: bool = False
    parallel_workers: int = DEFAULT_PARALLEL_WORKERS
    diagnostic_capture: bool = False


def run_variants(
    benchmarks: list[str], modulations: list[str], seeds: list[int]
) -> list[tuple[str, str, int]]:
    """Return the distinct benchmark/modulation/seed variants of a run in order.

    Plain variants don't depend on the seed and are therefore only run once.
    """
    return list(
        dict.fromkeys(
            (benchmark, modulation, variant_seed(modulation, seed))
            for benchmark in benchmarks
            for modulation in modulations
            for seed in seeds
        )
    )


def infer_provider(paths: EvaluationPaths, models: list[str]) -> str:
    """Resolve the only provider that contains every selected model."""
    registry = load_model_registry(paths.model_config_path)
    matches = [
        provider_name
        for provider_name in registry.provider_names()
        if set(models).issubset(registry.model_names(provider_name))
    ]
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise ValueError(
            "Could not infer provider for errored rows. Select a provider and retry."
        )
    raise ValueError(
        "Multiple providers contain the selected model names. Select a provider and retry."
    )


def validate_run_config(config: RunConfig, paths: EvaluationPaths) -> None:
    """Validate a run against configured providers and persisted benchmark variants."""
    options = discover_run_options(paths)
    providers = {
        provider["name"]: provider["models"] for provider in options["providers"]
    }
    if config.provider not in providers:
        raise ValueError(f"Unknown provider '{config.provider}'.")
    if not config.models:
        raise ValueError("Select at least one model.")
    unknown_models = sorted(set(config.models).difference(providers[config.provider]))
    if unknown_models:
        raise ValueError(
            f"Unknown model(s) for provider '{config.provider}': {', '.join(unknown_models)}."
        )
    if not config.benchmarks:
        raise ValueError("Select at least one benchmark.")
    if not config.modulations:
        raise ValueError("Select at least one modulation.")
    if not config.seeds:
        raise ValueError("Select at least one seed.")
    if config.max_samples is not None and config.max_samples < 1:
        raise ValueError("max_samples must be positive or null.")
    if config.sample_start < 0:
        raise ValueError("sample_start must be zero or positive.")
    if config.sample_end is not None and config.sample_end <= config.sample_start:
        raise ValueError("sample_end must be greater than sample_start.")
    if config.max_samples is not None and config.sample_end is not None:
        raise ValueError("Use either max_samples or sample_end, not both.")
    if config.retry_result_ids is not None and not config.retry_result_ids:
        raise ValueError("retry_result_ids must be null or non-empty.")
    if config.parallel and config.provider != "openrouter":
        raise ValueError("Parallel evaluation is currently only available for openrouter.")
    if not 1 <= config.parallel_workers <= MAX_PARALLEL_WORKERS:
        raise ValueError(
            f"parallel_workers must be between 1 and {MAX_PARALLEL_WORKERS}."
        )
    _validate_resume_config(config, paths)

    available = options["seeds"]
    for benchmark, modulation, seed in run_variants(
        config.benchmarks, config.modulations, config.seeds
    ):
        if benchmark not in available:
            raise ValueError(f"Unknown benchmark '{benchmark}'.")
        if seed not in available[benchmark].get(modulation, []):
            raise ValueError(
                f"Benchmark variant '{benchmark}/{modulation}' with seed {seed} does not exist."
            )
        benchmark_size = len(
            src.Benchmark.Load(
                benchmark,
                paths.benchmark_path,
                modulation,
                seed=seed,
                prefer_latest=True,
            )
        )
        if benchmark_size == 0:
            raise ValueError(
                f"Benchmark variant '{benchmark}/{modulation}' with seed {seed} is empty."
            )
        if config.sample_start >= benchmark_size:
            raise ValueError(
                f"sample_start must be smaller than the size of "
                f"'{benchmark}/{modulation}' with seed {seed} ({benchmark_size})."
            )
        judge = options.get("judges", {}).get(benchmark, {}).get(modulation)
        if judge is not None:
            _validate_judge(judge, benchmark, modulation, providers)


def _validate_resume_config(config: RunConfig, paths: EvaluationPaths) -> None:
    if config.resume_run_id is None:
        return
    if config.retry_result_ids is not None:
        raise ValueError("Use either resume_run_id or retry_result_ids, not both.")
    variants = run_variants(config.benchmarks, config.modulations, config.seeds)
    if len(config.models) != 1 or len(variants) != 1:
        raise ValueError(
            "resume_run_id requires exactly one model, benchmark, modulation, and seed."
        )
    resumed_run = get_run(paths.database_path, config.resume_run_id)
    if resumed_run is None:
        raise ValueError(f"Run #{config.resume_run_id} does not exist.")
    if (resumed_run["model"], resumed_run["benchmark"], resumed_run["modulation"], resumed_run["seed"]) != (
        config.models[0],
        *variants[0],
    ):
        raise ValueError(
            "resume_run_id must match the selected model, benchmark, modulation, and seed."
        )


def _validate_judge(
    judge: dict, benchmark: str, modulation: str, providers: dict[str, list[str]]
) -> None:
    judge_provider = judge.get("provider")
    judge_model = judge.get("model")
    if judge_provider not in providers:
        raise ValueError(
            f"Unknown LLM judge provider '{judge_provider}' for "
            f"benchmark variant '{benchmark}/{modulation}'."
        )
    if judge_model not in providers[judge_provider]:
        raise ValueError(
            f"Unknown LLM judge model '{judge_model}' for provider "
            f"'{judge_provider}' on benchmark variant '{benchmark}/{modulation}'."
        )
