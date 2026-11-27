"""Safe request inspection helpers for evaluation diagnostics."""

import src
from src.benchmarks.sample import render_prompt
from src.evaluation.diagnostics import redact_diagnostic_value
from src.models import create_request_kwargs, load_model_registry

from .config import get_benchmark_path, get_model_config_path


def preview_evaluation_request(
    *,
    provider_name: str,
    model_name: str,
    benchmark_name: str,
    modulation: str,
    seed: int,
    sample_index: int,
) -> dict:
    registry = load_model_registry(get_model_config_path())
    if provider_name not in registry.providers:
        raise ValueError(f"Unknown provider '{provider_name}'.")
    model = registry.resolve_models(provider_name, [model_name])[0]
    provider = registry.providers[provider_name]
    benchmark = src.Benchmark.Load(
        benchmark_name,
        get_benchmark_path(),
        modulation,
        seed=seed,
        prefer_latest=True,
    )
    if sample_index >= len(benchmark):
        raise ValueError(
            f"Sample index {sample_index} is outside benchmark size {len(benchmark)}."
        )
    sample = benchmark[sample_index]
    return {
        "provider": provider_name,
        "provider_type": provider.type,
        "provider_base_url": provider.base_url,
        "model": model_name,
        "resolved_model": model.model,
        "benchmark": benchmark_name,
        "modulation": modulation,
        "seed": benchmark.seed,
        "sample_index": sample_index,
        "benchmark_size": len(benchmark),
        "messages": [
            {"role": "system", "content": benchmark.system_prompt},
            {"role": "user", "content": render_prompt(sample)},
        ],
        "reference_answer": sample.answer,
        "comparison_type": benchmark.comparison_type,
        "answer_extraction": benchmark.answer_extraction,
        "request_options": redact_diagnostic_value(
            create_request_kwargs(provider, model)
        ),
        "judge": redact_diagnostic_value(benchmark.llm_judge.to_dict()),
    }
