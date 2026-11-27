"""Discovery of models, benchmark variants, judges, and resumable runs."""

import json

import src
from src.database import (
    DatabaseSchemaError,
    DatabaseUnavailableError,
    get_recent_runs,
)
from src.evaluation.judge_config import load_judge_registry
from src.models import load_model_registry
from src.modulations import MODULATIONS, modulation_definition_details

from .paths import EvaluationPaths


def discover_run_options(paths: EvaluationPaths) -> dict:
    """Return the configured options available for a new evaluation run."""
    registry = load_model_registry(paths.model_config_path)
    judge_registry = load_judge_registry(paths.judge_config_path)
    providers = [
        {"name": name, "models": registry.model_names(name)}
        for name in registry.provider_names()
    ]
    benchmarks: dict[str, list[str]] = {}
    seeds: dict[str, dict[str, list[int]]] = {}
    judges: dict[str, dict[str, dict | None]] = {}

    connection = None
    try:
        connection, cursor = src.connect_to_benchmark_database(
            paths.benchmark_path, noexist_ok=False
        )
        rows = cursor.execute(
            """
            SELECT name, modulation, seed, llm_judge
            FROM benchmarks
            ORDER BY name, modulation, seed, creation_date, id
            """
        ).fetchall()
    except FileNotFoundError:
        rows = []
    finally:
        if connection is not None:
            connection.close()

    for benchmark_name, modulation, seed, llm_judge_raw in rows:
        benchmark_modulations = benchmarks.setdefault(benchmark_name, [])
        if modulation not in benchmark_modulations:
            benchmark_modulations.append(modulation)
        variant_seeds = seeds.setdefault(benchmark_name, {}).setdefault(modulation, [])
        if seed not in variant_seeds:
            variant_seeds.append(seed)
        judges.setdefault(benchmark_name, {})[modulation] = _judge_payload_from_json(
            llm_judge_raw, judge_registry=judge_registry
        )

    try:
        recent_runs = get_recent_runs(
            paths.database_path, benchmark_path=paths.benchmark_path
        )
    except (DatabaseSchemaError, DatabaseUnavailableError):
        recent_runs = []

    return {
        "providers": providers,
        "benchmarks": benchmarks,
        "seeds": seeds,
        "modulation_definitions": sorted(MODULATIONS),
        "modulation_definition_details": modulation_definition_details(),
        "judges": judges,
        "recent_runs": recent_runs,
    }


def _judge_payload_from_json(raw: str | None, *, judge_registry) -> dict | None:
    if not raw:
        return None
    try:
        judge = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(judge, dict) or not judge.get("enabled", False):
        return None

    judge_name = judge.get("judge") or None
    if judge_name is not None:
        definition = judge_registry.resolve(judge_name)
        return {
            "enabled": True,
            "judge": judge_name,
            "provider": definition.provider,
            "model": definition.model,
            "save_output": bool(judge.get("save_output", True)),
        }
    return {
        "enabled": True,
        "judge": None,
        "provider": judge.get("provider"),
        "model": judge.get("model"),
        "save_output": bool(judge.get("save_output", True)),
    }
