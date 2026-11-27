from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from src.benchmarks.names import DEFAULT_SEED
from src.evaluation.run_config import DEFAULT_PARALLEL_WORKERS, MAX_PARALLEL_WORKERS


class HealthResponse(BaseModel):
    ok: bool
    database_path: str
    message: str | None = None


class AvailableResponse(BaseModel):
    models: list[str]
    benchmarks: list[str]
    modulations: list[str]
    seeds: list[int] = Field(default_factory=list)


class CurrentItem(BaseModel):
    key: str | None = None
    benchmark: str
    modulation: str
    seed: int = DEFAULT_SEED
    model: str
    item: int
    total: int
    sample_start: int = 0
    sample_end: int | None = None
    benchmark_total: int | None = None


class Overall(BaseModel):
    completed: int
    total: int


class RequestProgress(BaseModel):
    key: str | None = None
    sample_index: int
    benchmark: str
    modulation: str
    seed: int = DEFAULT_SEED
    model: str
    state: Literal["running", "completed", "error"]
    started_at: str
    duration_seconds: float | None = None
    error_message: str | None = None


class RunTemplateConfig(BaseModel):
    """A reusable run configuration; it never continues a specific earlier run."""

    model_config = ConfigDict(extra="forbid")

    provider: str
    models: list[str] = Field(min_length=1)
    benchmarks: list[str] = Field(min_length=1)
    modulations: list[str] = Field(min_length=1)
    seeds: list[int] = Field(default_factory=lambda: [DEFAULT_SEED], min_length=1)
    max_samples: int | None = Field(default=None, ge=1)
    sample_start: int = Field(default=0, ge=0)
    sample_end: int | None = Field(default=None, ge=1)
    track_format_errors: bool = True
    track_provider_errors: bool = True
    parallel: bool = False
    parallel_workers: int = Field(
        default=DEFAULT_PARALLEL_WORKERS, ge=1, le=MAX_PARALLEL_WORKERS
    )
    diagnostic_capture: bool = False


class RunRequest(RunTemplateConfig):
    resume_run_id: int | None = Field(default=None, ge=1)


class RunTemplateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    config: RunTemplateConfig


class RunTemplateResponse(BaseModel):
    id: int
    name: str
    config: RunTemplateConfig
    created_at: str


class RunChainCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)


class RunChainStepRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int | None = None
    label: str = Field(min_length=1, max_length=120)
    config: RunTemplateConfig


class RunChainUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    steps: list[RunChainStepRequest] | None = None


class RunChainStepJob(BaseModel):
    job_id: str
    state: Literal["queued", "running", "done", "error", "cancelled"]
    submitted_at: str
    started_at: str | None = None
    finished_at: str | None = None
    message: str | None = None
    run_ids: list[int] = Field(default_factory=list)


class RunChainStepResponse(BaseModel):
    id: int
    position: int
    label: str
    config: RunTemplateConfig
    job: RunChainStepJob | None = None


class RunChainResponse(BaseModel):
    id: int
    name: str
    created_at: str
    steps: list[RunChainStepResponse]


class RerunErrorsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str | None = None
    result_ids: list[int] = Field(min_length=1)
    parallel: bool = False
    parallel_workers: int = Field(
        default=DEFAULT_PARALLEL_WORKERS, ge=1, le=MAX_PARALLEL_WORKERS
    )


class RunConfigResponse(BaseModel):
    provider: str
    models: list[str]
    benchmarks: list[str]
    modulations: list[str]
    seeds: list[int] = Field(default_factory=lambda: [DEFAULT_SEED])
    max_samples: int | None
    track_format_errors: bool = True
    track_provider_errors: bool = True
    retry_result_ids: list[int] | None = None
    resume_run_id: int | None = None
    sample_start: int = 0
    sample_end: int | None = None
    parallel: bool = False
    parallel_workers: int = DEFAULT_PARALLEL_WORKERS
    diagnostic_capture: bool = False


class ProviderOption(BaseModel):
    name: str
    models: list[str]


class LLMJudgeOption(BaseModel):
    enabled: bool
    judge: str | None = None
    provider: str | None = None
    model: str | None = None
    save_output: bool = True


class PosthocJudgeDefinition(BaseModel):
    name: str
    provider: str
    model: str
    resolved_model: str


class PosthocJudgeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    judge: str = Field(min_length=1)
    scope: Literal["all_failures", "format_errors", "selected"] = "all_failures"
    result_ids: list[int] | None = None
    parallel: bool = False
    parallel_workers: int = Field(
        default=DEFAULT_PARALLEL_WORKERS, ge=1, le=MAX_PARALLEL_WORKERS
    )


class PosthocJudgeJobResponse(BaseModel):
    job_id: str
    run_id: int
    judge: str
    state: Literal["queued", "running", "done", "error", "stopped"]
    submitted_at: str
    started_at: str | None = None
    finished_at: str | None = None
    total: int
    completed: int
    accepted: int
    rejected: int
    errors: int
    message: str
    parallel: bool = False
    parallel_workers: int = DEFAULT_PARALLEL_WORKERS


class RecentRunOption(BaseModel):
    run_id: int
    model: str
    benchmark: str
    modulation: str
    seed: int = DEFAULT_SEED
    time_start: str | None = None
    sample_start: int
    sample_end: int | None = None
    benchmark_total: int | None = None
    completed: int
    next_start: int


class ModulationDefinitionOption(BaseModel):
    name: str
    type: str
    system_text: str | None = None
    custom: bool
    category: str = "other"


class RunOptionsResponse(BaseModel):
    providers: list[ProviderOption]
    benchmarks: dict[str, list[str]]
    seeds: dict[str, dict[str, list[int]]] = Field(default_factory=dict)
    """Stored seeds per benchmark and modulation."""
    modulation_definitions: list[str] = Field(default_factory=list)
    modulation_definition_details: list[ModulationDefinitionOption] = Field(
        default_factory=list
    )
    judges: dict[str, dict[str, LLMJudgeOption | None]] = Field(default_factory=dict)
    recent_runs: list[RecentRunOption] = Field(default_factory=list)
    diagnostics_logging_enabled: bool = False


class DiagnosticPreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    model: str
    benchmark: str
    modulation: str
    seed: int = DEFAULT_SEED
    sample_index: int = Field(ge=0)


class DiagnosticMessage(BaseModel):
    role: Literal["system", "user"]
    content: str


class DiagnosticPreviewResponse(BaseModel):
    provider: str
    provider_type: str
    provider_base_url: str | None
    model: str
    resolved_model: str
    benchmark: str
    modulation: str
    seed: int
    sample_index: int
    benchmark_size: int
    messages: list[DiagnosticMessage]
    reference_answer: str
    comparison_type: Literal["equals", "contains"]
    answer_extraction: Literal["none", "last_line"]
    request_options: dict
    judge: dict


class DiagnosticEvent(BaseModel):
    job_id: str
    sequence: int
    run_id: int | None = None
    sample_index: int | None = None
    timestamp: str
    stage: str
    level: Literal["info", "warning", "error"] = "info"
    duration_seconds: float | None = None
    payload: dict = Field(default_factory=dict)


class ChatOptionsResponse(BaseModel):
    providers: list[ProviderOption]
    benchmarks: list[str]
    modulations_by_benchmark: dict[str, list[str]]
    seeds: dict[str, dict[str, list[int]]] = Field(default_factory=dict)
    sample_preview_limit: int


class ChatSampleResponse(BaseModel):
    benchmark: str
    index: int
    plain_question: str
    modulated_question: str
    plain_answer: str
    modulated_answer: str
    comparison_type: Literal["equals", "contains"]
    system_prompt_plain: str
    system_prompt_modulated: str


class ChatRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    model: str
    benchmark: str | None = None
    sample_index: int | None = Field(default=None, ge=0)
    comparison_modulation: str
    seed: int = DEFAULT_SEED
    question: str | None = None
    modulated_question: str | None = None
    reference_answer: str | None = None
    system_prompt: str | None = None
    system_prompt_left: str | None = None
    system_prompt_right: str | None = None
    temperature: float | None = Field(default=None, ge=0, le=2)
    max_tokens: int | None = Field(default=None, ge=1)


class ChatEvaluationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reference_answer: str | None = None
    answer_left: str
    answer_right: str
    comparison_type: Literal["equals", "contains"] = "equals"
    answer_extraction: Literal["none", "last_line"] = "none"


class ChatEvaluationResponse(BaseModel):
    left_correct: bool | None
    right_correct: bool | None
    error: str | None = None


class CreateModulationDefinitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    system_text: str = Field(min_length=1)
    overwrite: bool = False


class CreateModulationDefinitionResponse(BaseModel):
    definition: ModulationDefinitionOption
    modulation_definitions: list[str]
    modulation_definition_details: list[ModulationDefinitionOption]


class CreateModulationsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    benchmarks: list[str] = Field(min_length=1)
    steps: list[str] = Field(min_length=1)
    overwrite: bool = False
    seeds: list[int] = Field(default_factory=lambda: [DEFAULT_SEED], min_length=1)


class CreateModulationsResponse(BaseModel):
    name: str
    created: list[str]
    skipped: list[str]
    benchmarks: dict[str, list[str]]
    seeds: dict[str, dict[str, list[int]]] = Field(default_factory=dict)


class AnalysisRunSummary(BaseModel):
    run_id: int
    model: str
    benchmark: str
    modulation: str
    seed: int = DEFAULT_SEED
    system_prompt: str
    time_start: str | None = None
    sample_start: int
    sample_end: int | None = None
    benchmark_size: int | None = None
    completed: int
    correct_count: int
    incorrect_count: int
    accuracy: float | None
    error_count: int
    judge_count: int
    thinking_count: int
    avg_reasoning_tokens: float | None
    max_reasoning_tokens: int | None
    avg_judge_reasoning_tokens: float | None
    max_judge_reasoning_tokens: int | None


class RunSubmissionResponse(BaseModel):
    job_id: str
    state: Literal["queued"]
    queue_position: int


class RunJobResponse(BaseModel):
    job_id: str
    config: RunConfigResponse
    state: Literal["running", "done", "error"]
    submitted_at: str
    started_at: str | None = None
    last_update: str | None = None
    finished_at: str | None = None
    current: CurrentItem | None = None
    combinations: dict[str, CurrentItem] = Field(default_factory=dict)
    overall: Overall | None = None
    message: str | None = None
    requests: list[RequestProgress] = Field(default_factory=list)
    diagnostic_events: list[DiagnosticEvent] = Field(default_factory=list)


class QueuedRunJobResponse(BaseModel):
    job_id: str
    position: int
    config: RunConfigResponse
    submitted_at: str


class StatusResponse(BaseModel):
    state: Literal["idle", "queued", "running", "done", "error"]
    active: RunJobResponse | None = None
    queued: list[QueuedRunJobResponse]
    last_finished: RunJobResponse | None = None


class ResultRow(BaseModel):
    result_id: int
    index: int
    sample_index: int | None = None
    question: str
    truth: str
    prediction: str
    correct: bool
    deterministic_correct: bool | None = None
    judge_correct: bool | None = None
    human_correct: bool | None = None
    human_reviewed_at: str | None = None
    time: float | None
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None
    reasoning_tokens: int | None
    judge_evaluation: str | None
    judge_reasoning_tokens: int | None
    judge_used: bool
    judge_error: str | None
    error_type: str | None
    error_message: str | None
    error_details: str | None
    benchmark: str
    modulation: str
    seed: int = DEFAULT_SEED
    model: str
    run_id: int


class HumanReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verdict: bool | None


class ResultDetail(BaseModel):
    result_id: int
    sample_index: int | None = None
    question: str
    truth: str
    prediction: str
    thinking: str
    correct: bool
    deterministic_correct: bool | None = None
    judge_correct: bool | None = None
    human_correct: bool | None = None
    human_reviewed_at: str | None = None
    time: float | None
    prompt_tokens: int | None
    completion_tokens: int | None
    total_tokens: int | None
    reasoning_tokens: int | None
    judge_evaluation: str | None
    judge_reasoning_tokens: int | None
    judge_used: bool = False
    judge_error: str | None = None
    error_type: str | None
    error_message: str | None
    error_details: str | None
    benchmark: str
    modulation: str
    seed: int = DEFAULT_SEED
    model: str
    run_id: int
    system_prompt: str
    time_start: str | None = None
    sample_start: int
    sample_end: int | None = None
    benchmark_size: int | None = None
