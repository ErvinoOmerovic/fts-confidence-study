"""API job queue for evaluation runs, persisted so waiting jobs survive restarts."""

from collections import deque
from collections.abc import Sequence
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from threading import Lock, Thread
from typing import Callable, Literal
from uuid import uuid4

from src.benchmarks.names import DEFAULT_SEED
from src.database import (
    append_debug_event,
    get_results_for_retry,
    list_run_jobs,
    save_run_job,
)
from src.evaluation.paths import EvaluationPaths
from src.evaluation.run_catalog import discover_run_options as discover_catalog_options
from src.evaluation.run_config import (
    DEFAULT_PARALLEL_WORKERS,
    RunConfig,
    infer_provider,
    validate_run_config,
)
from src.evaluation.runner import run_evaluation
from src.models import load_model_registry
from src.benchmarks.workflows import (
    create_modulation_definition as create_definition,
    create_modulation_variants as create_variants,
)

from .config import (
    diagnostics_logging_enabled,
    get_benchmark_path,
    get_database_path,
    get_judge_config_path,
    get_model_config_path,
)


JobState = Literal["queued", "running", "done", "error", "cancelled"]
Evaluator = Callable[..., None]
MAX_REQUEST_HISTORY = 500


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _paths(
    *,
    model_config_path: Path | None = None,
    benchmark_path: Path | None = None,
    judge_config_path: Path | None = None,
) -> EvaluationPaths:
    return EvaluationPaths(
        benchmark_path=benchmark_path or get_benchmark_path(),
        database_path=get_database_path(),
        model_config_path=model_config_path or get_model_config_path(),
        judge_config_path=judge_config_path or get_judge_config_path(),
    )


def discover_run_options(
    model_config_path: Path | None = None,
    benchmark_path: Path | None = None,
    judge_config_path: Path | None = None,
) -> dict:
    """API adapter for evaluation catalog discovery."""
    return discover_catalog_options(
        _paths(
            model_config_path=model_config_path,
            benchmark_path=benchmark_path,
            judge_config_path=judge_config_path,
        )
    )


def validate_run(config: RunConfig) -> None:
    """API adapter for validating a run against the configured catalog."""
    validate_run_config(config, _paths())


def create_modulation_definition(
    *, name: str, system_text: str, overwrite: bool = False
) -> dict:
    """API adapter for custom modulation-definition creation."""
    return create_definition(name=name, system_text=system_text, overwrite=overwrite)


def create_modulation_variants(
    *,
    benchmarks: list[str],
    steps: list[str],
    overwrite: bool = False,
    seeds: Sequence[int] = (DEFAULT_SEED,),
    benchmark_path: Path | None = None,
) -> dict:
    """API adapter for benchmark-modulation creation."""
    return create_variants(
        benchmarks=benchmarks,
        steps=steps,
        overwrite=overwrite,
        seeds=seeds,
        paths=_paths(benchmark_path=benchmark_path),
    )


@dataclass
class RunJob:
    job_id: str
    config: RunConfig
    state: JobState = "queued"
    submitted_at: str = field(default_factory=now)
    started_at: str | None = None
    last_update: str | None = None
    finished_at: str | None = None
    current: dict | None = None
    combinations: dict[str, dict] = field(default_factory=dict)
    overall: dict | None = None
    message: str | None = None
    requests: list[dict] = field(default_factory=list)
    diagnostic_events: list[dict] = field(default_factory=list)
    diagnostic_sequence: int = 0
    run_ids: list[int] = field(default_factory=list)
    chain_step_id: int | None = None


class RunManager:
    """Serialize evaluation jobs and expose their current status to the API."""

    def __init__(self, evaluator: Evaluator = run_evaluation) -> None:
        self._evaluator = evaluator
        self._lock = Lock()
        self._queue: deque[RunJob] = deque()
        self._active: RunJob | None = None
        self._last_finished: RunJob | None = None
        self._worker_running = False

    def submit(self, config: RunConfig) -> dict:
        validate_run_config(config, _paths())
        return self._enqueue(config)

    def submit_chain(self, steps: list[tuple[int, RunConfig]]) -> list[dict]:
        """Queue every step of a chain in order, or none if any step is invalid."""
        step_ids = {step_id for step_id, _ in steps}
        with self._lock:
            pending = list(self._queue) + ([self._active] if self._active else [])
        if any(job.chain_step_id in step_ids for job in pending):
            raise ValueError("This chain is already queued or running.")
        paths = _paths()
        for _, config in steps:
            validate_run_config(config, paths)
        return [
            self._enqueue(config, chain_step_id=step_id) for step_id, config in steps
        ]

    def _enqueue(self, config: RunConfig, *, chain_step_id: int | None = None) -> dict:
        job = RunJob(job_id=str(uuid4()), config=config, chain_step_id=chain_step_id)
        self._persist(self._stored(job))
        with self._lock:
            self._queue.append(job)
            position = len(self._queue)
            self._start_worker()
        return {"job_id": job.job_id, "state": "queued", "queue_position": position}

    def _start_worker(self) -> None:
        if not self._worker_running:
            self._worker_running = True
            Thread(target=self._work, daemon=True).start()

    def cancel(self, job_id: str) -> dict | None:
        """Remove a waiting job from the queue; running jobs cannot be cancelled."""
        with self._lock:
            if self._active is not None and self._active.job_id == job_id:
                raise ValueError("A running evaluation cannot be cancelled.")
            job = next((job for job in self._queue if job.job_id == job_id), None)
            if job is None:
                return None
            self._queue.remove(job)
            job.state = "cancelled"
            job.finished_at = now()
            job.message = "Cancelled before it started"
        self._persist(self._stored(job))
        return {"job_id": job.job_id, "state": job.state}

    def recover(self, database_path: Path) -> None:
        """Requeue jobs that were waiting when the backend stopped."""
        requeued = []
        for payload in list_run_jobs(database_path, states=("queued", "running")):
            job = RunJob(**{**payload, "config": RunConfig(**payload["config"])})
            if job.state == "running":
                job.state = "error"
                job.finished_at = now()
                job.message = (
                    "Evaluation interrupted by backend restart. "
                    "Continue it from the previous run."
                )
                save_run_job(database_path, self._stored(job))
            else:
                requeued.append(job)
        with self._lock:
            self._queue.extend(requeued)
            if self._queue:
                self._start_worker()

    def submit_error_rerun(
        self,
        *,
        result_ids: list[int],
        provider: str | None = None,
        parallel: bool = False,
        parallel_workers: int = DEFAULT_PARALLEL_WORKERS,
    ) -> dict:
        paths = _paths()
        rows = get_results_for_retry(paths.database_path, result_ids)
        if not rows:
            raise ValueError("No errored result rows found for rerun.")

        models = sorted({row["model"] for row in rows})
        config = RunConfig(
            provider=provider or infer_provider(paths, models),
            models=models,
            benchmarks=sorted({row["benchmark"] for row in rows}),
            modulations=sorted({row["modulation"] for row in rows}),
            seeds=sorted({row["seed"] for row in rows}),
            retry_result_ids=sorted({int(row["result_id"]) for row in rows}),
            parallel=parallel,
            parallel_workers=parallel_workers,
        )
        validate_run_config(config, paths)
        return self._enqueue(config)

    def status(self) -> dict:
        with self._lock:
            active = self._serialize_job(self._active) if self._active else None
            queued = [
                {
                    "job_id": job.job_id,
                    "position": position,
                    "config": asdict(job.config),
                    "submitted_at": job.submitted_at,
                }
                for position, job in enumerate(self._queue, start=1)
            ]
            last_finished = (
                self._serialize_job(self._last_finished) if self._last_finished else None
            )

        state = (
            active["state"]
            if active
            else (
                "queued"
                if queued
                else (last_finished["state"] if last_finished else "idle")
            )
        )
        return {
            "state": state,
            "active": active,
            "queued": queued,
            "last_finished": last_finished,
        }

    def has_active_run(self, run_id: int) -> bool:
        """Return whether a running or queued-resume job can still write this run."""
        with self._lock:
            if self._active is not None and (
                run_id in self._active.run_ids
                or self._active.config.resume_run_id == run_id
            ):
                return True
            return any(job.config.resume_run_id == run_id for job in self._queue)

    @staticmethod
    def _serialize_job(job: RunJob) -> dict:
        return deepcopy({**asdict(job), "config": asdict(job.config)})

    def _work(self) -> None:
        while True:
            with self._lock:
                if not self._queue:
                    self._worker_running = False
                    return
                job = self._queue.popleft()
                job.state = "running"
                job.started_at = now()
                job.last_update = job.started_at
                job.message = "Starting evaluation"
                self._active = job
            self._persist(self._stored(job))

            try:
                paths = _paths()
                registry = load_model_registry(paths.model_config_path)
                models = registry.resolve_models(job.config.provider, job.config.models)
                retry_rows = (
                    get_results_for_retry(paths.database_path, job.config.retry_result_ids)
                    if job.config.retry_result_ids is not None
                    else None
                )
                self._evaluator(
                    provider_name=job.config.provider,
                    models=models,
                    benchmarks=job.config.benchmarks,
                    modulations=job.config.modulations,
                    seeds=job.config.seeds,
                    max_size=job.config.max_samples,
                    sample_start=job.config.sample_start,
                    sample_end=job.config.sample_end,
                    track_format_errors=job.config.track_format_errors,
                    track_provider_errors=job.config.track_provider_errors,
                    retry_rows=retry_rows,
                    resume_run_id=job.config.resume_run_id,
                    parallel=job.config.parallel,
                    parallel_workers=job.config.parallel_workers,
                    diagnostic_capture=job.config.diagnostic_capture,
                    benchmark_path=paths.benchmark_path,
                    database_path=paths.database_path,
                    model_config_path=paths.model_config_path,
                    progress_callback=lambda event: self._on_event(job, event),
                )
                self._finish(job, "done", "Evaluation completed")
            except Exception as exc:
                self._finish(job, "error", str(exc))

    def _on_event(self, job: RunJob, event: dict) -> None:
        with self._lock:
            if self._active is not job:
                return
            job.last_update = now()
            match event["event"]:
                case "job_started":
                    job.overall = {"completed": 0, "total": event["total"]}
                    job.message = "Running evaluation"
                case "setup_started":
                    job.message = event.get("message", "Preparing evaluation")
                case "combination_started":
                    combination = {
                        "key": event.get("key"),
                        "benchmark": event["benchmark"],
                        "modulation": event["modulation"],
                        "seed": event.get("seed", DEFAULT_SEED),
                        "model": event["model"],
                        "item": 0,
                        "total": event["total"],
                        "sample_start": event.get("sample_start", 0),
                        "sample_end": event.get("sample_end"),
                        "benchmark_total": event.get("benchmark_total"),
                        "run_id": event.get("run_id"),
                    }
                    if event.get("run_id") is not None and event["run_id"] not in job.run_ids:
                        job.run_ids.append(event["run_id"])
                    job.current = combination
                    if combination["key"] is not None:
                        job.combinations[combination["key"]] = combination
                    job.message = "Running evaluation"
                case "combination_finished":
                    job.combinations.pop(event["key"], None)
                case "request_started":
                    job.requests.append(
                        {
                            "key": event.get("key"),
                            "sample_index": event["sample_index"],
                            "benchmark": event["benchmark"],
                            "modulation": event["modulation"],
                            "seed": event.get("seed", DEFAULT_SEED),
                            "model": event["model"],
                            "state": "running",
                            "started_at": now(),
                            "duration_seconds": None,
                            "error_message": None,
                        }
                    )
                    self._trim_request_history(job)
                case "request_finished":
                    for request in reversed(job.requests):
                        if request["state"] != "running":
                            continue
                        if request["sample_index"] != event["sample_index"]:
                            continue
                        key = event.get("key")
                        if key is not None and request.get("key") != key:
                            continue
                        request["state"] = event["state"]
                        request["duration_seconds"] = event["duration_seconds"]
                        request["error_message"] = event.get("error_message")
                        break
                case "sample_completed":
                    key = event.get("key")
                    current_combination = (
                        job.combinations.get(key) if key else job.current
                    )
                    if current_combination:
                        current_combination["item"] = event["item"]
                    elif job.current:
                        job.current["item"] = event["item"]
                    if job.overall:
                        job.overall["completed"] += 1
                case "job_failed":
                    job.message = event.get("message")
                case "diagnostic" if job.config.diagnostic_capture:
                    self._capture_diagnostic(job, event)

    @staticmethod
    def _trim_request_history(job: RunJob) -> None:
        """Keep recent timing data without dropping requests still in flight."""
        excess = len(job.requests) - MAX_REQUEST_HISTORY
        if excess <= 0:
            return
        kept = []
        dropped = 0
        for request in job.requests:
            if dropped < excess and request["state"] != "running":
                dropped += 1
                continue
            kept.append(request)
        if dropped:
            job.requests[:] = kept

    def _capture_diagnostic(self, job: RunJob, event: dict) -> None:
        job.diagnostic_sequence += 1
        diagnostic = {
            "job_id": job.job_id,
            "sequence": job.diagnostic_sequence,
            "run_id": event.get("run_id"),
            "sample_index": event.get("sample_index"),
            "timestamp": now(),
            "stage": event["stage"],
            "level": event.get("level", "info"),
            "duration_seconds": event.get("duration_seconds"),
            "payload": event.get("payload", {}),
        }
        job.diagnostic_events.append(diagnostic)
        if len(job.diagnostic_events) > 200:
            del job.diagnostic_events[:-200]
        if diagnostics_logging_enabled():
            try:
                append_debug_event(get_database_path(), diagnostic)
            except Exception:
                # Diagnostics must never alter the outcome of an evaluation.
                diagnostic["payload"] = {
                    **diagnostic["payload"],
                    "persistence_warning": "This event is available only in live status.",
                }

    def _finish(
        self, job: RunJob, state: Literal["done", "error"], message: str
    ) -> None:
        finished_at = now()
        outcome = {"state": state, "message": message, "finished_at": finished_at}
        # Store the outcome before the job is reported as finished.
        self._persist({**self._stored(job), **outcome})
        with self._lock:
            job.state = state
            job.message = message
            job.finished_at = finished_at
            job.last_update = finished_at
            self._last_finished = job
            self._active = None

    @staticmethod
    def _stored(job: RunJob) -> dict:
        """Durable fields only; live progress is kept in memory."""
        return {
            "job_id": job.job_id,
            "chain_step_id": job.chain_step_id,
            "state": job.state,
            "config": asdict(job.config),
            "submitted_at": job.submitted_at,
            "started_at": job.started_at,
            "finished_at": job.finished_at,
            "message": job.message,
            "run_ids": list(job.run_ids),
        }

    def _persist(self, payload: dict) -> None:
        try:
            save_run_job(_paths().database_path, payload)
        except Exception:
            # Persistence must never stop the queue; the job stays tracked in memory.
            pass


run_manager = RunManager()
