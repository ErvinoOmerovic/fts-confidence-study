from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
from typing import Callable, Iterable, Iterator, TypeVar

import src
from src.benchmarks.sample import render_prompt
from src.clock import timestamp
from src.database import connect_to_result_database
from src.evaluation.judge_runner import LLMJudgeRunner
from src.evaluation.judge_config import (
    judge_config_path_from_model_config,
    load_judge_registry,
)
from src.evaluation.answers import AnswerExtraction
from src.evaluation.diagnostics import redact_diagnostic_value
from src.models import (
    ModelConfig,
    create_model_client,
    create_request_kwargs,
    load_model_registry,
    pull_model,
)
from src.benchmarks.names import DEFAULT_SEED
from src.evaluation.run_config import DEFAULT_PARALLEL_WORKERS, run_variants


ProgressCallback = Callable[[dict], None]
T = TypeVar("T")
S = TypeVar("S")


@dataclass
class _Combination:
    """One model/benchmark/modulation run scheduled through the shared pool."""

    key: str
    benchmark_name: str
    modulation: str
    seed: int
    model: ModelConfig
    benchmark: "src.Benchmark"
    run_id: int
    request_kwargs: dict
    total: int
    completed: int = 0


def _parallel_map(
    function: Callable[[S], T],
    items: Iterable[S],
    *,
    workers: int = DEFAULT_PARALLEL_WORKERS,
) -> Iterator[T]:
    """Map lazily with bounded in-flight work through one shared worker pool."""
    executor = ThreadPoolExecutor(max_workers=workers)
    pending: set[Future[T]] = set()
    remaining = iter(items)
    try:
        for _ in range(workers):
            try:
                item = next(remaining)
            except StopIteration:
                break
            pending.add(executor.submit(function, item))

        while pending:
            done, pending = wait(pending, return_when=FIRST_COMPLETED)
            for future in done:
                yield future.result()
                try:
                    item = next(remaining)
                except StopIteration:
                    continue
                pending.add(executor.submit(function, item))
    finally:
        for future in pending:
            future.cancel()
        executor.shutdown(wait=True, cancel_futures=True)


def _load_benchmark(
    name: str,
    path: str | Path,
    modulation: str,
    seed: int,
    answer_extraction: AnswerExtraction | None,
) -> src.Benchmark:
    """Resolve the newest variant represented by the run API's name/modulation/seed triple."""
    return src.Benchmark.Load(
        name,
        path,
        modulation,
        answer_extraction=answer_extraction,
        seed=seed,
        prefer_latest=True,
    )


def _notify(callback: ProgressCallback | None, event: str, **details) -> None:
    if callback is not None:
        callback({"event": event, **details})


def _sample_range(
    benchmark_size: int,
    *,
    sample_start: int,
    sample_end: int | None,
    max_size: int | None,
) -> tuple[int, int]:
    if sample_end is not None:
        stop = sample_end
    elif max_size is not None:
        stop = sample_start + max_size
    else:
        stop = benchmark_size
    return sample_start, min(stop, benchmark_size)


def _retry_indices(
    benchmark: src.Benchmark,
    retry_rows: list[dict] | None,
    *,
    benchmark_name: str,
    modulation: str,
    seed: int,
    model_name: str,
) -> set[int] | None:
    if retry_rows is None:
        return None

    pending = [
        row
        for row in retry_rows
        if row["benchmark"] == benchmark_name
        and row["modulation"] == modulation
        and row["seed"] == seed
        and row["model"] == model_name
    ]
    if not pending:
        return set()

    wanted: dict[tuple[str, str], int] = {}
    for row in pending:
        key = (row["question"], row["truth"])
        wanted[key] = wanted.get(key, 0) + 1

    out: set[int] = set()
    for index, sample in enumerate(benchmark):
        key = (render_prompt(sample), sample.answer)
        remaining = wanted.get(key, 0)
        if remaining <= 0:
            continue
        out.add(index)
        wanted[key] = remaining - 1

    return out


def _has_retry_variant(
    retry_rows: list[dict] | None,
    *,
    benchmark_name: str,
    modulation: str,
    seed: int,
) -> bool:
    if retry_rows is None:
        return True
    return any(
        row["benchmark"] == benchmark_name
        and row["modulation"] == modulation
        and row["seed"] == seed
        for row in retry_rows
    )


def _create_or_resume_run(
    cur,
    *,
    resume_run_id: int | None,
    model_name: str,
    benchmark_name: str,
    modulation: str,
    seed: int,
    system_prompt: str,
    sample_start: int,
    sample_end: int,
    benchmark_size: int,
) -> int:
    if resume_run_id is None:
        cur.execute(
            """
            INSERT INTO runs (
                model, benchmark, modulation, seed, system_prompt,
                sample_start, sample_end, benchmark_size, time_start
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                model_name,
                benchmark_name,
                modulation,
                seed,
                system_prompt,
                sample_start,
                sample_end,
                benchmark_size,
                timestamp(),
            ),
        )
        return cur.execute("SELECT last_insert_rowid() FROM runs LIMIT 1").fetchone()[0]

    row = cur.execute(
        """
        SELECT model, benchmark, modulation, seed
        FROM runs
        WHERE id = ?
        """,
        (resume_run_id,),
    ).fetchone()
    if row is None:
        raise ValueError(f"Run #{resume_run_id} does not exist.")
    if row != (model_name, benchmark_name, modulation, seed):
        raise ValueError(
            "resume_run_id must match the selected model, benchmark, modulation, and seed."
        )

    cur.execute(
        """
        UPDATE runs
        SET
            sample_end = CASE
                WHEN sample_end IS NULL THEN NULL
                ELSE MAX(sample_end, ?)
            END,
            benchmark_size = ?,
            system_prompt = ?
        WHERE id = ?
        """,
        (sample_end, benchmark_size, system_prompt, resume_run_id),
    )
    return resume_run_id


def run_evaluation(
    provider_name: str,
    models: list[ModelConfig],
    benchmarks: list[str],
    modulations: list[str],
    max_size: int | None,
    benchmark_path: str | Path,
    database_path: str | Path,
    model_config_path: str | Path,
    answer_extraction: AnswerExtraction | None = None,
    sample_start: int = 0,
    sample_end: int | None = None,
    track_format_errors: bool = True,
    track_provider_errors: bool = True,
    retry_rows: list[dict] | None = None,
    resume_run_id: int | None = None,
    progress_callback: ProgressCallback | None = None,
    parallel: bool = False,
    parallel_workers: int = DEFAULT_PARALLEL_WORKERS,
    diagnostic_capture: bool = False,
    seeds: list[int] | None = None,
) -> None:
    """Evaluate every model on every benchmark/modulation/seed variant.

    ``seeds`` defaults to the default seed; plain variants are evaluated once regardless.
    """
    seeds = seeds or [DEFAULT_SEED]
    variants = [
        variant
        for variant in run_variants(benchmarks, modulations, seeds)
        if _has_retry_variant(
            retry_rows,
            benchmark_name=variant[0],
            modulation=variant[1],
            seed=variant[2],
        )
    ]
    registry = load_model_registry(model_config_path)
    judge_registry = load_judge_registry(
        judge_config_path_from_model_config(model_config_path)
    )
    provider = registry.providers[provider_name]
    if parallel and provider_name != "openrouter":
        raise ValueError(
            "Parallel evaluation is currently only available for openrouter."
        )
    client = create_model_client(provider)
    judge_runner = LLMJudgeRunner(
        registry=registry,
        judge_registry=judge_registry,
        create_model_client=create_model_client,
        create_request_kwargs=create_request_kwargs,
    )
    sizes = []
    for benchmark_name, modulation, seed in variants:
        benchmark = _load_benchmark(
            benchmark_name,
            benchmark_path,
            modulation,
            seed,
            answer_extraction,
        )
        for model in models:
            retry_sample_indices = _retry_indices(
                benchmark,
                retry_rows,
                benchmark_name=benchmark_name,
                modulation=modulation,
                seed=seed,
                model_name=model.name,
            )
            if retry_sample_indices is not None:
                sizes.append(len(retry_sample_indices))
                continue

            start, stop = _sample_range(
                len(benchmark),
                sample_start=sample_start,
                sample_end=sample_end,
                max_size=max_size,
            )
            sizes.append(stop - start)
    _notify(progress_callback, "job_started", total=sum(sizes))
    if diagnostic_capture:
        _notify(
            progress_callback,
            "diagnostic",
            stage="run_started",
            payload={
                "provider": provider_name,
                "models": [model.name for model in models],
                "benchmarks": benchmarks,
                "modulations": modulations,
                "seeds": seeds,
                "sample_start": sample_start,
                "sample_end": sample_end,
                "parallel": parallel,
                "parallel_workers": parallel_workers,
            },
        )

    if provider.type == "ollama" and provider.pull:
        _notify(progress_callback, "setup_started", message="Pulling models")
        for model in models:
            pull_model(provider, model.model)

    judge_benchmarks = [
        _load_benchmark(
            benchmark_name,
            benchmark_path,
            modulation,
            seed,
            answer_extraction,
        )
        for benchmark_name, modulation, seed in variants
    ]
    if judge_runner.required_pull_models(judge_benchmarks):
        _notify(progress_callback, "setup_started", message="Pulling judge models")
        judge_runner.pull_required_models(judge_benchmarks)

    con = None
    try:
        con, cur = connect_to_result_database(database_path)
        def work_items() -> Iterator[tuple[_Combination, int]]:
            """Resolve combinations lazily as shared worker slots become available."""
            for benchmark_name, modulation, seed in variants:
                benchmark = _load_benchmark(
                    benchmark_name,
                    benchmark_path,
                    modulation,
                    seed,
                    answer_extraction,
                )
                base_start, base_stop = _sample_range(
                    len(benchmark),
                    sample_start=sample_start,
                    sample_end=sample_end,
                    max_size=max_size,
                )

                for model in models:
                    start, stop = base_start, base_stop
                    retry_sample_indices = _retry_indices(
                        benchmark,
                        retry_rows,
                        benchmark_name=benchmark_name,
                        modulation=modulation,
                        seed=seed,
                        model_name=model.name,
                    )
                    if retry_sample_indices is not None:
                        if not retry_sample_indices:
                            continue
                        start = 0
                        stop = len(benchmark)
                        sample_indices = sorted(retry_sample_indices)
                    else:
                        sample_indices = list(range(start, stop))

                    key = f"{benchmark_name}|{modulation}|{seed}|{model.name}"
                    total = len(sample_indices)
                    run_id = _create_or_resume_run(
                        cur,
                        resume_run_id=resume_run_id,
                        model_name=model.name,
                        benchmark_name=benchmark_name,
                        modulation=modulation,
                        seed=seed,
                        system_prompt=benchmark.system_prompt,
                        sample_start=start,
                        sample_end=stop,
                        benchmark_size=len(benchmark),
                    )
                    con.commit()
                    _notify(
                        progress_callback,
                        "combination_started",
                        key=key,
                        benchmark=benchmark_name,
                        modulation=modulation,
                        seed=seed,
                        model=model.name,
                        total=total,
                        sample_start=start,
                        sample_end=stop,
                        benchmark_total=len(benchmark),
                        run_id=run_id,
                    )
                    request_kwargs = create_request_kwargs(provider, model)
                    if diagnostic_capture:
                        _notify(
                            progress_callback,
                            "diagnostic",
                            stage="combination_resolved",
                            run_id=run_id,
                            payload={
                                "benchmark": benchmark_name,
                                "modulation": modulation,
                                "seed": seed,
                                "model": model.name,
                                "resolved_model": model.model,
                                "system_prompt": benchmark.system_prompt,
                                "comparison_type": benchmark.comparison_type,
                                "answer_extraction": benchmark.answer_extraction,
                                "request_options": redact_diagnostic_value(
                                    request_kwargs
                                ),
                                "sample_count": total,
                            },
                        )
                    combination = _Combination(
                        key=key,
                        benchmark_name=benchmark_name,
                        modulation=modulation,
                        seed=seed,
                        model=model,
                        benchmark=benchmark,
                        run_id=run_id,
                        request_kwargs=request_kwargs,
                        total=total,
                    )
                    for index in sample_indices:
                        yield combination, index

        def evaluate(item: tuple[_Combination, int]):
            combination, index = item
            benchmark = combination.benchmark
            model = combination.model
            _notify(
                progress_callback,
                "request_started",
                key=combination.key,
                sample_index=index,
                benchmark=combination.benchmark_name,
                modulation=combination.modulation,
                seed=combination.seed,
                model=model.name,
            )
            started = perf_counter()
            if diagnostic_capture:
                sample = benchmark[index]
                _notify(
                    progress_callback,
                    "diagnostic",
                    stage="provider_request",
                    run_id=combination.run_id,
                    sample_index=index,
                    payload={
                        "model": model.name,
                        "resolved_model": model.model,
                        "question": render_prompt(sample),
                        "reference_answer": sample.answer,
                    },
                )
            try:
                result = benchmark.evaluate_sample(
                    model.model,
                    index,
                    client=client,
                    track_format_errors=track_format_errors,
                    track_provider_errors=track_provider_errors,
                    **combination.request_kwargs,
                )
            except Exception as exc:
                duration = perf_counter() - started
                if diagnostic_capture:
                    _notify(
                        progress_callback,
                        "diagnostic",
                        stage="provider_request",
                        level="error",
                        run_id=combination.run_id,
                        sample_index=index,
                        duration_seconds=duration,
                        payload={
                            "outcome": "exception",
                            "exception_type": type(exc).__name__,
                        },
                    )
                _notify(
                    progress_callback,
                    "request_finished",
                    key=combination.key,
                    sample_index=index,
                    duration_seconds=duration,
                    state="error",
                    error_message="Evaluation request failed.",
                )
                raise
            provider_duration = perf_counter() - started
            if diagnostic_capture:
                _notify(
                    progress_callback,
                    "diagnostic",
                    stage="provider_response",
                    run_id=combination.run_id,
                    sample_index=index,
                    duration_seconds=provider_duration,
                    level="warning" if result.error_type else "info",
                    payload={
                        "prediction": result.prediction,
                        "thinking": result.thoughts,
                        "prompt_tokens": result.prompt_tokens,
                        "completion_tokens": result.completion_tokens,
                        "reasoning_tokens": result.reasoning_tokens,
                        "deterministic_correct": result.correct,
                        "error_type": result.error_type,
                        "error_message": result.error_message,
                        "error_details": result.error_details,
                    },
                )
            judge_started = perf_counter()
            judge_evaluation = judge_runner.evaluate_result_safely(
                benchmark=benchmark,
                result=result,
                skip_provider_errors=True,
            )
            if diagnostic_capture:
                _notify(
                    progress_callback,
                    "diagnostic",
                    stage="evaluation_complete",
                    run_id=combination.run_id,
                    sample_index=index,
                    duration_seconds=perf_counter() - judge_started,
                    level="error" if judge_evaluation.error else "info",
                    payload={
                        "strict_correct": result.correct,
                        "judge_used": judge_evaluation.used,
                        "final_correct": judge_evaluation.correct,
                        "judge_error": judge_evaluation.error,
                    },
                )
            _notify(
                progress_callback,
                "request_finished",
                key=combination.key,
                sample_index=index,
                duration_seconds=perf_counter() - started,
                state=(
                    "error"
                    if result.error_type == "provider_error"
                    else "completed"
                ),
                error_message=(
                    result.error_message
                    if result.error_type == "provider_error"
                    else None
                ),
            )
            return combination, index, result, judge_evaluation

        evaluations = (
            _parallel_map(evaluate, work_items(), workers=parallel_workers)
            if parallel
            else (evaluate(item) for item in work_items())
        )
        for combination, sample_index, result, judge_evaluation in evaluations:
            cur.execute(
                """
                INSERT INTO results (
                    run_id, sample_index, question, truth, prediction, thoughts,
                    correct, deterministic_correct, judge_correct, time,
                    prompt_tokens, completion_tokens, reasoning_tokens,
                    judge_evaluation, judge_reasoning_tokens, judge_used,
                    judge_error,
                    error_type, error_message, error_details
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    combination.run_id,
                    sample_index,
                    result.question,
                    result.truth,
                    result.prediction,
                    result.thoughts,
                    judge_evaluation.correct,
                    result.correct,
                    judge_evaluation.judge_correct,
                    result.time,
                    result.prompt_tokens,
                    result.completion_tokens,
                    result.reasoning_tokens,
                    judge_evaluation.evaluation,
                    judge_evaluation.reasoning_tokens,
                    judge_evaluation.used,
                    judge_evaluation.error,
                    result.error_type,
                    result.error_message,
                    result.error_details,
                ),
            )
            con.commit()
            if diagnostic_capture:
                _notify(
                    progress_callback,
                    "diagnostic",
                    stage="result_persisted",
                    run_id=combination.run_id,
                    sample_index=sample_index,
                    payload={"result_id": cur.lastrowid},
                )
            combination.completed += 1
            _notify(
                progress_callback,
                "sample_completed",
                key=combination.key,
                item=combination.completed,
            )
            if combination.completed == combination.total:
                _notify(
                    progress_callback,
                    "combination_finished",
                    key=combination.key,
                )

        _notify(progress_callback, "job_completed")
    except Exception as exc:
        _notify(progress_callback, "job_failed", message=str(exc))
        raise
    finally:
        if con is not None:
            con.close()
