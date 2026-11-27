from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request, Response

from src.database import (
    DatabaseSchemaError,
    DatabaseUnavailableError,
    check_database,
    create_run_chain,
    create_run_template,
    delete_run,
    delete_run_chain,
    delete_run_template,
    get_available,
    get_debug_events,
    get_result_detail,
    get_results,
    get_run_chain,
    list_run_chains,
    list_run_templates,
    list_runs,
    review_result,
    update_run_chain,
)
from src.benchmarks.names import DEFAULT_SEED
from src.evaluation.posthoc_judge import list_posthoc_judges, PosthocJudgeManager
from src.modulations import modulation_definition_details
from .config import (
    diagnostics_logging_enabled,
    get_database_path,
    get_judge_config_path,
    get_model_config_path,
)
from .diagnostics import preview_evaluation_request
from .run_manager import (
    RunConfig,
    RunManager,
    create_modulation_definition,
    create_modulation_variants,
    discover_run_options,
    validate_run,
)
from .schemas import (
    AnalysisRunSummary,
    AvailableResponse,
    CreateModulationDefinitionRequest,
    CreateModulationDefinitionResponse,
    CreateModulationsRequest,
    CreateModulationsResponse,
    DiagnosticEvent,
    DiagnosticPreviewRequest,
    DiagnosticPreviewResponse,
    HealthResponse,
    HumanReviewRequest,
    ModulationDefinitionOption,
    PosthocJudgeDefinition,
    PosthocJudgeJobResponse,
    PosthocJudgeRequest,
    ResultDetail,
    ResultRow,
    RerunErrorsRequest,
    RunChainCreateRequest,
    RunChainResponse,
    RunChainUpdateRequest,
    RunOptionsResponse,
    RunRequest,
    RunTemplateRequest,
    RunTemplateResponse,
    RunSubmissionResponse,
    ChatEvaluationRequest,
    ChatEvaluationResponse,
    ChatOptionsResponse,
    ChatRunRequest,
    ChatSampleResponse,
    StatusResponse,
)
from .chat import (
    evaluate_chat,
    get_chat_sample,
    list_chat_samples,
    chat_options,
    stream_chat_run,
)


router = APIRouter(prefix="/api")


@router.get("/health", response_model=HealthResponse)
def health(response: Response) -> HealthResponse:
    path = get_database_path()
    try:
        check_database(path)
    except DatabaseUnavailableError as exc:
        response.status_code = 503
        return HealthResponse(ok=False, database_path=str(path), message=str(exc))
    except DatabaseSchemaError as exc:
        response.status_code = 500
        return HealthResponse(ok=False, database_path=str(path), message=str(exc))

    return HealthResponse(ok=True, database_path=str(path))


@router.get("/available", response_model=AvailableResponse)
def available() -> dict[str, list]:
    return get_available(get_database_path())


@router.get("/dimensions", response_model=AvailableResponse)
def dimensions() -> dict[str, list]:
    return get_available(get_database_path())


@router.get("/status", response_model=StatusResponse)
def status(request: Request) -> dict:
    return _run_manager(request).status()


@router.get("/run-options", response_model=RunOptionsResponse)
def run_options() -> dict:
    return {
        **discover_run_options(),
        "diagnostics_logging_enabled": diagnostics_logging_enabled(),
    }


@router.post("/diagnostics/preview", response_model=DiagnosticPreviewResponse)
def diagnostic_preview(body: DiagnosticPreviewRequest) -> dict:
    try:
        return preview_evaluation_request(
            provider_name=body.provider,
            model_name=body.model,
            benchmark_name=body.benchmark,
            modulation=body.modulation,
            seed=body.seed,
            sample_index=body.sample_index,
        )
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/runs/{job_id}/diagnostics", response_model=list[DiagnosticEvent])
def run_diagnostics(
    job_id: str,
    after: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=2000)] = 500,
) -> list[dict]:
    return get_debug_events(get_database_path(), job_id, after=after, limit=limit)


@router.get("/judges", response_model=list[PosthocJudgeDefinition])
def judges() -> list[dict]:
    return list_posthoc_judges(
        model_config_path=get_model_config_path(),
        judge_config_path=get_judge_config_path(),
    )


@router.post(
    "/runs/{run_id}/judge",
    response_model=PosthocJudgeJobResponse,
    status_code=202,
)
def judge_run(run_id: int, body: PosthocJudgeRequest, request: Request) -> dict:
    try:
        return _posthoc_judge_manager(request).submit(
            run_id=run_id,
            judge=body.judge,
            database_path=get_database_path(),
            model_config_path=get_model_config_path(),
            judge_config_path=get_judge_config_path(),
            parallel=body.parallel,
            parallel_workers=body.parallel_workers,
            scope=body.scope,
            result_ids=body.result_ids,
        )
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/judge-jobs/{job_id}", response_model=PosthocJudgeJobResponse)
def judge_job(job_id: str, request: Request) -> dict:
    try:
        return _posthoc_judge_manager(request).status(job_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/judge-jobs/{job_id}/stop", response_model=PosthocJudgeJobResponse)
def stop_judge_job(job_id: str, request: Request) -> dict:
    try:
        return _posthoc_judge_manager(request).stop(job_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/chat/options", response_model=ChatOptionsResponse)
def chat_options_route() -> dict:
    return chat_options()


@router.get("/chat/samples", response_model=list[ChatSampleResponse])
def chat_samples(
    benchmark: str,
    modulation: str,
    seed: int = DEFAULT_SEED,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    search: str | None = None,
) -> list[dict]:
    return list_chat_samples(
        benchmark=benchmark,
        modulation=modulation,
        seed=seed,
        limit=limit,
        offset=offset,
        search=search,
    )


@router.get(
    "/chat/sample/{benchmark}/{modulation}/{index}",
    response_model=ChatSampleResponse,
)
def chat_sample(
    benchmark: str, modulation: str, index: int, seed: int = DEFAULT_SEED
) -> dict:
    return get_chat_sample(
        benchmark=benchmark,
        modulation=modulation,
        seed=seed,
        index=index,
    )


@router.post("/chat/stream")
def chat_stream(body: ChatRunRequest):
    return stream_chat_run(body)


@router.post("/chat/evaluate", response_model=ChatEvaluationResponse)
def chat_evaluate(body: ChatEvaluationRequest) -> dict:
    return evaluate_chat(body)


@router.get(
    "/modulations/definitions", response_model=list[ModulationDefinitionOption]
)
def modulation_definitions() -> list[dict]:
    return modulation_definition_details()


@router.post(
    "/modulations/definitions", response_model=CreateModulationDefinitionResponse
)
def create_modulation_definition_route(body: CreateModulationDefinitionRequest) -> dict:
    try:
        return create_modulation_definition(
            name=body.name,
            system_text=body.system_text,
            overwrite=body.overwrite,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/modulations/create", response_model=CreateModulationsResponse)
def create_modulations(body: CreateModulationsRequest) -> dict:
    try:
        return create_modulation_variants(
            benchmarks=body.benchmarks,
            steps=body.steps,
            overwrite=body.overwrite,
            seeds=body.seeds,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/runs", response_model=list[AnalysisRunSummary])
def runs(
    limit: Annotated[int, Query(ge=1, le=2000)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[dict]:
    return list_runs(get_database_path(), limit=limit, offset=offset)


@router.delete("/runs/{run_id}")
def remove_run(run_id: int, request: Request) -> dict:
    if _run_manager(request).has_active_run(run_id):
        raise HTTPException(
            status_code=409,
            detail=f"Run #{run_id} is active or queued for resume and cannot be deleted.",
        )
    if _posthoc_judge_manager(request).has_active_run(run_id):
        raise HTTPException(
            status_code=409,
            detail=f"Run #{run_id} is currently being judged and cannot be deleted.",
        )
    deleted = delete_run(get_database_path(), run_id)
    if deleted is None:
        raise HTTPException(status_code=404, detail=f"Run #{run_id} was not found.")
    return deleted


@router.post("/runs", response_model=RunSubmissionResponse, status_code=202)
def submit_run(body: RunRequest, request: Request) -> dict:
    try:
        return _run_manager(request).submit(RunConfig(**body.model_dump()))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post(
    "/runs/rerun-errors", response_model=RunSubmissionResponse, status_code=202
)
def rerun_errors(body: RerunErrorsRequest, request: Request) -> dict:
    try:
        return _run_manager(request).submit_error_rerun(
            result_ids=body.result_ids,
            provider=body.provider,
            parallel=body.parallel,
            parallel_workers=body.parallel_workers,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.delete("/runs/queue/{job_id}")
def cancel_queued_run(job_id: str, request: Request) -> dict:
    try:
        cancelled = _run_manager(request).cancel(job_id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if cancelled is None:
        raise HTTPException(status_code=404, detail="Queued run was not found.")
    return cancelled


@router.get("/run-templates", response_model=list[RunTemplateResponse])
def run_templates() -> list[dict]:
    return list_run_templates(get_database_path())


@router.post("/run-templates", response_model=RunTemplateResponse, status_code=201)
def create_run_template_route(body: RunTemplateRequest) -> dict:
    config = body.config.model_dump()
    try:
        validate_run(RunConfig(**config))
        return create_run_template(
            get_database_path(), name=body.name.strip(), config=config
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.delete("/run-templates/{template_id}")
def remove_run_template(template_id: int) -> dict:
    if not delete_run_template(get_database_path(), template_id):
        raise HTTPException(status_code=404, detail="Template was not found.")
    return {"id": template_id, "deleted": True}


@router.get("/run-chains", response_model=list[RunChainResponse])
def run_chains() -> list[dict]:
    return list_run_chains(get_database_path())


@router.post("/run-chains", response_model=RunChainResponse, status_code=201)
def create_run_chain_route(body: RunChainCreateRequest) -> dict:
    return create_run_chain(get_database_path(), name=body.name.strip())


@router.patch("/run-chains/{chain_id}", response_model=RunChainResponse)
def update_run_chain_route(chain_id: int, body: RunChainUpdateRequest) -> dict:
    steps = (
        [step.model_dump() for step in body.steps] if body.steps is not None else None
    )
    try:
        chain = update_run_chain(
            get_database_path(),
            chain_id,
            name=body.name.strip() if body.name is not None else None,
            steps=steps,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if chain is None:
        raise HTTPException(status_code=404, detail="Chain was not found.")
    return chain


@router.delete("/run-chains/{chain_id}")
def remove_run_chain(chain_id: int) -> dict:
    if not delete_run_chain(get_database_path(), chain_id):
        raise HTTPException(status_code=404, detail="Chain was not found.")
    return {"id": chain_id, "deleted": True}


@router.post(
    "/run-chains/{chain_id}/start", response_model=RunChainResponse, status_code=202
)
def start_run_chain(chain_id: int, request: Request) -> dict:
    database_path = get_database_path()
    chain = get_run_chain(database_path, chain_id)
    if chain is None:
        raise HTTPException(status_code=404, detail="Chain was not found.")
    if not chain["steps"]:
        raise HTTPException(status_code=422, detail="Add at least one step first.")
    try:
        _run_manager(request).submit_chain(
            [(step["id"], RunConfig(**step["config"])) for step in chain["steps"]]
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    started = get_run_chain(database_path, chain_id)
    assert started is not None
    return started


@router.get("/results", response_model=list[ResultRow])
def results(
    model: Annotated[list[str] | None, Query()] = None,
    benchmark: Annotated[list[str] | None, Query()] = None,
    modulation: Annotated[list[str] | None, Query()] = None,
    seed: Annotated[list[int] | None, Query()] = None,
    run_id: Annotated[list[int] | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=50000)] = 5000,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[dict]:
    return get_results(
        get_database_path(),
        models=model,
        benchmarks=benchmark,
        modulations=modulation,
        seeds=seed,
        run_ids=run_id,
        limit=limit,
        offset=offset,
    )


@router.get("/runs/{run_id}/results", response_model=list[ResultRow])
def run_results(
    run_id: int,
    limit: Annotated[int, Query(ge=1, le=50000)] = 10000,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[dict]:
    return get_results(
        get_database_path(), run_ids=[run_id], limit=limit, offset=offset
    )


@router.get("/results/{result_id}", response_model=ResultDetail)
def result_detail(result_id: int) -> dict:
    payload = get_result_detail(get_database_path(), result_id)
    if payload is None:
        raise HTTPException(status_code=404, detail="Result not found.")
    return payload


@router.patch("/results/{result_id}/review", response_model=ResultDetail)
def result_review(result_id: int, body: HumanReviewRequest) -> dict:
    payload = review_result(get_database_path(), result_id, body.verdict)
    if payload is None:
        raise HTTPException(status_code=404, detail="Result not found.")
    return payload


def _run_manager(request: Request) -> RunManager:
    return request.app.state.run_manager


def _posthoc_judge_manager(request: Request) -> PosthocJudgeManager:
    return request.app.state.posthoc_judge_manager
