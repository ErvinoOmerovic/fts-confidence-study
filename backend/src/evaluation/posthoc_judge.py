"""Post-hoc LLM judging for persisted deterministic failures."""

from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sqlite3
from threading import Event, Lock, Thread
from typing import Literal
from uuid import uuid4

from src.database import connect_to_result_database
from src.database.posthoc_jobs import (
    list_posthoc_jobs,
    load_posthoc_job,
    save_posthoc_job,
    upsert_posthoc_job,
)
from src.models import create_model_client, create_request_kwargs, load_model_registry

from .judge import JudgeResult, evaluate_with_llm_judge
from .judge_config import load_judge_registry
from .run_config import DEFAULT_PARALLEL_WORKERS, MAX_PARALLEL_WORKERS

PosthocJudgeState = Literal["queued", "running", "done", "error", "stopped"]
PosthocJudgeScope = Literal["all_failures", "format_errors", "selected"]
MAX_POSTHOC_JOBS = 100


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


@dataclass
class PosthocJudgeJob:
    job_id: str
    run_id: int
    judge: str
    state: PosthocJudgeState = "queued"
    submitted_at: str = field(default_factory=_now)
    started_at: str | None = None
    finished_at: str | None = None
    total: int = 0
    completed: int = 0
    accepted: int = 0
    rejected: int = 0
    errors: int = 0
    message: str = "Queued"
    parallel: bool = False
    parallel_workers: int = DEFAULT_PARALLEL_WORKERS


class PosthocJudgeManager:
    """Run auditable judge-only jobs without repeating model inference."""

    def __init__(self) -> None:
        self._jobs: dict[str, PosthocJudgeJob] = {}
        self._stop_events: dict[str, Event] = {}
        self._database_path: Path | None = None
        self._lock = Lock()

    def submit(
        self,
        *,
        run_id: int,
        judge: str,
        database_path: Path,
        model_config_path: Path,
        judge_config_path: Path,
        parallel: bool = False,
        parallel_workers: int = DEFAULT_PARALLEL_WORKERS,
        scope: PosthocJudgeScope = "all_failures",
        result_ids: list[int] | None = None,
        background: bool = True,
    ) -> dict:
        definition = load_judge_registry(judge_config_path).resolve(judge)
        registry = load_model_registry(model_config_path)
        registry.resolve_models(definition.provider, [definition.model])
        if parallel and definition.provider != "openrouter":
            raise ValueError(
                "Parallel post-hoc judging is currently available only for openrouter."
            )
        if not 1 <= parallel_workers <= MAX_PARALLEL_WORKERS:
            raise ValueError(
                f"parallel_workers must be between 1 and {MAX_PARALLEL_WORKERS}."
            )
        candidates = _load_candidates(
            database_path, run_id=run_id, scope=scope, result_ids=result_ids
        )

        with self._lock:
            self._database_path = database_path
            if any(
                item.run_id == run_id and item.state in {"queued", "running"}
                for item in self._jobs.values()
            ):
                raise ValueError(f"Run #{run_id} already has an active judge job.")
            job = PosthocJudgeJob(
                job_id=str(uuid4()),
                run_id=run_id,
                judge=judge,
                total=len(candidates),
                parallel=parallel,
                parallel_workers=parallel_workers,
            )
            self._jobs[job.job_id] = job
            self._stop_events[job.job_id] = Event()
            self._trim()

        try:
            save_posthoc_job(database_path, self.status(job.job_id))
        except sqlite3.IntegrityError as exc:
            with self._lock:
                self._jobs.pop(job.job_id, None)
                self._stop_events.pop(job.job_id, None)
            raise ValueError(f"Run #{run_id} already has an active judge job.") from exc

        if background:
            Thread(
                target=self._run,
                args=(job.job_id, candidates, database_path, model_config_path, judge_config_path),
                daemon=True,
            ).start()
        else:
            self._run(job.job_id, candidates, database_path, model_config_path, judge_config_path)
        return self.status(job.job_id)

    def stop(self, job_id: str) -> dict:
        self.status(job_id)
        with self._lock:
            job = self._jobs[job_id]
            if job.state not in {"queued", "running"}:
                return deepcopy(asdict(job))
            self._stop_events.setdefault(job_id, Event()).set()
            job.message = "Stopping post-hoc judging"
            payload = deepcopy(asdict(job))
            database_path = self._database_path
        if database_path is not None:
            save_posthoc_job(database_path, payload)
        return payload

    def status(self, job_id: str) -> dict:
        with self._lock:
            job = self._jobs.get(job_id)
            database_path = self._database_path
        if job is None and database_path is not None:
            payload = load_posthoc_job(database_path, job_id)
            if payload is not None:
                job = PosthocJudgeJob(**payload)
                with self._lock:
                    self._jobs[job_id] = job
                    self._trim()
        if job is None:
            raise ValueError(f"Judge job '{job_id}' was not found.")
        return deepcopy(asdict(job))

    def has_active_run(self, run_id: int) -> bool:
        with self._lock:
            return any(
                job.run_id == run_id and job.state in {"queued", "running"}
                for job in self._jobs.values()
            )

    def _run(
        self,
        job_id: str,
        candidates: list[dict],
        database_path: Path,
        model_config_path: Path,
        judge_config_path: Path,
    ) -> None:
        self._update(
            job_id,
            state="running",
            started_at=_now(),
            message="Judging deterministic failures",
        )
        connection = None
        try:
            judge_name = self.status(job_id)["judge"]
            definition = load_judge_registry(judge_config_path).resolve(judge_name)
            registry = load_model_registry(model_config_path)
            provider = registry.providers[definition.provider]
            model = registry.resolve_models(definition.provider, [definition.model])[0]
            client = create_model_client(provider)
            request_options = create_request_kwargs(provider, model)
            status = self.status(job_id)
            snapshot = {
                "judge": judge_name,
                "provider": provider.name,
                "model": model.model,
                "system_prompt": definition.system_prompt,
                "request_options": request_options,
            }
            configuration_hash = hashlib.sha256(
                json.dumps(snapshot, sort_keys=True).encode()
            ).hexdigest()

            connection, cursor = connect_to_result_database(database_path)
            upsert_posthoc_job(cursor, self.status(job_id))
            connection.commit()

            def evaluate(candidate: dict) -> JudgeResult:
                return evaluate_with_llm_judge(
                    client=client,
                    model=model.model,
                    question=candidate["question"],
                    reference_answer=candidate["truth"],
                    candidate_answer=candidate["prediction"],
                    system_prompt=definition.system_prompt,
                    **request_options,
                )

            def persist(
                candidate: dict,
                result: JudgeResult | None = None,
                error: Exception | None = None,
            ) -> None:
                if error is None:
                    if result is None:
                        raise ValueError("Judge result is required when no error occurred.")
                    _persist_judgement(
                        cursor,
                        candidate=candidate,
                        snapshot=snapshot,
                        configuration_hash=configuration_hash,
                        verdict=result.correct,
                        evaluation=result.evaluation,
                        reasoning_tokens=result.reasoning_tokens,
                    )
                    self._increment(
                        job_id,
                        accepted=1 if result.correct else 0,
                        rejected=0 if result.correct else 1,
                    )
                else:
                    _persist_judgement(
                        cursor,
                        candidate=candidate,
                        snapshot=snapshot,
                        configuration_hash=configuration_hash,
                        error=str(error).strip() or error.__class__.__name__,
                    )
                    self._increment(job_id, errors=1)
                self._increment(job_id, completed=1)
                upsert_posthoc_job(cursor, self.status(job_id))
                connection.commit()

            if status["parallel"] and len(candidates) > 1:
                workers = min(status["parallel_workers"], len(candidates))
                with ThreadPoolExecutor(max_workers=workers) as executor:
                    futures: dict[Future[JudgeResult], dict] = {
                        executor.submit(evaluate, candidate): candidate
                        for candidate in candidates
                    }
                    for future in as_completed(futures):
                        candidate = futures[future]
                        try:
                            result = future.result()
                        except Exception as exc:
                            persist(candidate, error=exc)
                        else:
                            persist(candidate, result=result)
                        if self._stop_requested(job_id):
                            for pending in futures:
                                pending.cancel()
                            break
            else:
                for candidate in candidates:
                    if self._stop_requested(job_id):
                        break
                    try:
                        result = evaluate(candidate)
                    except Exception as exc:
                        persist(candidate, error=exc)
                    else:
                        persist(candidate, result=result)

            stopped = self._stop_requested(job_id)
            self._update(
                job_id,
                state="stopped" if stopped else "done",
                finished_at=_now(),
                message=(
                    "Post-hoc judging stopped"
                    if stopped
                    else "No unjudged deterministic failures found"
                    if not candidates
                    else "Post-hoc judging completed"
                ),
            )
            upsert_posthoc_job(cursor, self.status(job_id))
            connection.commit()
        except Exception as exc:
            if connection is not None:
                connection.rollback()
            self._update(
                job_id,
                state="error",
                finished_at=_now(),
                message=str(exc).strip() or exc.__class__.__name__,
            )
            try:
                save_posthoc_job(database_path, self.status(job_id))
            except Exception:
                pass
        finally:
            if connection is not None:
                connection.close()
            with self._lock:
                self._stop_events.pop(job_id, None)

    def _stop_requested(self, job_id: str) -> bool:
        with self._lock:
            event = self._stop_events.get(job_id)
            return event.is_set() if event is not None else False

    def _increment(self, job_id: str, **changes: int) -> None:
        with self._lock:
            job = self._jobs[job_id]
            for name, amount in changes.items():
                setattr(job, name, getattr(job, name) + amount)

    def _update(self, job_id: str, **changes) -> None:
        with self._lock:
            job = self._jobs[job_id]
            for name, value in changes.items():
                setattr(job, name, value)

    def recover(self, database_path: Path) -> None:
        recovered = []
        for stored_payload in list_posthoc_jobs(
            database_path, limit=MAX_POSTHOC_JOBS
        ):
            # Databases previously opened by prism_v2 can also contain jobs for
            # pre-tests. This migration supports run jobs only, so retain those
            # records in SQLite but do not load them into the run job manager.
            if stored_payload.get("run_id") is None:
                continue
            payload = dict(stored_payload)
            payload.pop("pretest_id", None)
            job = PosthocJudgeJob(**payload)
            if job.state in {"queued", "running"}:
                job.state = "error"
                job.finished_at = _now()
                job.message = "Post-hoc judging interrupted by backend restart"
                save_posthoc_job(database_path, asdict(job))
            recovered.append(job)
        with self._lock:
            self._database_path = database_path
            for job in reversed(recovered):
                self._jobs[job.job_id] = job
            self._trim()

    def _trim(self) -> None:
        while len(self._jobs) > MAX_POSTHOC_JOBS:
            del self._jobs[next(iter(self._jobs))]


def list_posthoc_judges(
    *, model_config_path: Path, judge_config_path: Path
) -> list[dict]:
    registry = load_model_registry(model_config_path)
    definitions = load_judge_registry(judge_config_path)
    result = []
    for name, definition in sorted(definitions.judges.items()):
        try:
            model = registry.resolve_models(definition.provider, [definition.model])[0]
        except (KeyError, ValueError):
            continue
        result.append(
            {
                "name": name,
                "provider": definition.provider,
                "model": definition.model,
                "resolved_model": model.model,
            }
        )
    return result


def _load_candidates(
    path: Path,
    *,
    run_id: int,
    scope: PosthocJudgeScope = "all_failures",
    result_ids: list[int] | None = None,
) -> list[dict]:
    connection, cursor = connect_to_result_database(path)
    connection.row_factory = None
    try:
        if cursor.execute("SELECT id FROM runs WHERE id = ?", (run_id,)).fetchone() is None:
            raise ValueError(f"Run #{run_id} does not exist.")
        filters = [
            "run_id = ?",
            "COALESCE(deterministic_correct, correct) = 0",
            "COALESCE(error_type, '') != 'provider_error'",
            "judge_correct IS NULL",
            "human_correct IS NULL",
            # Legacy rows did not retain separate strict/judge verdicts.
            "judge_evaluation IS NULL",
            "(judge_used = 0 OR judge_error IS NOT NULL)",
        ]
        params: list[object] = [run_id]
        if scope == "format_errors":
            filters.append("error_type = 'answer_format'")
        elif scope == "selected":
            selected = sorted(set(result_ids or []))
            if not selected:
                raise ValueError("Selected judging requires at least one result ID.")
            placeholders = ", ".join("?" for _ in selected)
            filters.append(f"rowid IN ({placeholders})")
            params.extend(selected)
        elif scope != "all_failures":
            raise ValueError(f"Unknown post-hoc judge scope '{scope}'.")
        rows = cursor.execute(
            f"""
            SELECT rowid, run_id, question, truth, prediction
            FROM results
            WHERE {' AND '.join(filters)}
            ORDER BY rowid
            """,
            params,
        ).fetchall()
    finally:
        connection.close()
    return [
        {
            "result_id": row[0],
            "run_id": row[1],
            "question": row[2],
            "truth": row[3],
            "prediction": row[4],
        }
        for row in rows
    ]


def _persist_judgement(
    cursor: sqlite3.Cursor,
    *,
    candidate: dict,
    snapshot: dict,
    configuration_hash: str,
    verdict: bool | None = None,
    evaluation: str | None = None,
    reasoning_tokens: int | None = None,
    error: str | None = None,
) -> None:
    cursor.execute(
        """
        INSERT INTO result_judgements (
            result_id, run_id, judge_name, provider, model, system_prompt,
            request_options, configuration_hash, verdict, evaluation,
            reasoning_tokens, error, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(result_id, configuration_hash) DO UPDATE SET
            verdict = excluded.verdict,
            evaluation = excluded.evaluation,
            reasoning_tokens = excluded.reasoning_tokens,
            error = excluded.error,
            created_at = excluded.created_at
        """,
        (
            candidate["result_id"],
            candidate["run_id"],
            snapshot["judge"],
            snapshot["provider"],
            snapshot["model"],
            snapshot["system_prompt"],
            json.dumps(snapshot["request_options"], sort_keys=True),
            configuration_hash,
            verdict,
            evaluation,
            reasoning_tokens,
            error,
            _now(),
        ),
    )
    if error is None:
        cursor.execute(
            """
            UPDATE results
            SET correct = COALESCE(human_correct, ?), judge_correct = ?,
                judge_evaluation = ?, judge_reasoning_tokens = ?, judge_used = 1,
                judge_error = NULL
            WHERE rowid = ? AND run_id = ?
            """,
            (
                verdict,
                verdict,
                evaluation,
                reasoning_tokens,
                candidate["result_id"],
                candidate["run_id"],
            ),
        )
    else:
        cursor.execute(
            """
            UPDATE results SET judge_used = 1, judge_error = ?
            WHERE rowid = ? AND run_id = ?
            """,
            (error, candidate["result_id"], candidate["run_id"]),
        )
    if cursor.rowcount != 1:
        raise ValueError("Post-hoc judgement target no longer exists.")


posthoc_judge_manager = PosthocJudgeManager()
