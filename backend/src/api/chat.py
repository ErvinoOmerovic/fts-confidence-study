import json
from queue import Empty, Queue
from threading import Thread
from time import time
from typing import Any, Iterable, Literal

from fastapi import HTTPException
from fastapi.responses import StreamingResponse

import src
from src.benchmarks.names import DEFAULT_SEED
from src.chat.samples import get_sample, list_samples, load_pair
from src.chat.contracts import ChatSampleError
from src.benchmarks.sample import render_prompt
from src.evaluation.answers import AnswerExtraction, ExpectedAnswerFormat, compare_answers
from src.evaluation.errors import classify_provider_error
from src.models import (
    ChatResponse,
    ModelClient,
    ModelConfig,
    ProviderConfig,
    create_model_client,
    create_request_kwargs,
    load_model_registry,
)

from .config import get_benchmark_path, get_model_config_path
from .run_manager import discover_run_options
from .schemas import (
    ChatEvaluationRequest,
    ChatRunRequest,
)


SAMPLE_PREVIEW_LIMIT = 50
Side = Literal["left", "right"]


def chat_options() -> dict:
    options = discover_run_options()
    return {
        "providers": options["providers"],
        "benchmarks": sorted(options["benchmarks"].keys()),
        "modulations_by_benchmark": options["benchmarks"],
        "seeds": options["seeds"],
        "sample_preview_limit": SAMPLE_PREVIEW_LIMIT,
    }


def list_chat_samples(
    *,
    benchmark: str,
    modulation: str,
    seed: int = DEFAULT_SEED,
    limit: int = 20,
    offset: int = 0,
    search: str | None = None,
) -> list[dict]:
    try:
        return list_samples(
            benchmark=benchmark,
            modulation=modulation,
            seed=seed,
            root=get_benchmark_path(),
            limit=limit,
            offset=offset,
            search=search,
        )
    except ChatSampleError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


def get_chat_sample(
    *, benchmark: str, modulation: str, index: int, seed: int = DEFAULT_SEED
) -> dict:
    try:
        return get_sample(
            benchmark=benchmark,
            modulation=modulation,
            seed=seed,
            index=index,
            root=get_benchmark_path(),
        )
    except ChatSampleError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


def stream_chat_run(body: ChatRunRequest) -> StreamingResponse:
    registry = load_model_registry(get_model_config_path())
    provider, model = _resolve_model(registry, body.provider, body.model)
    try:
        client = create_model_client(provider)
        request_kwargs = create_request_kwargs(
            provider,
            model,
            temperature=body.temperature,
            max_tokens=body.max_tokens,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    prompt_pair = _resolve_prompt_pair(body)

    def generate() -> Iterable[str]:
        yield _line(
            "start",
            {
                "model": body.model,
                "provider": body.provider,
                "question_left": prompt_pair["question_left"],
                "question_right": prompt_pair["question_right"],
                "reference_left": prompt_pair["reference_left"],
                "reference_right": prompt_pair["reference_right"],
            },
        )

        q: Queue[dict] = Queue()
        threads = [
            Thread(
                target=_run_side,
                args=(
                    "left",
                    q,
                    client,
                    model.model,
                    prompt_pair["system_prompt_left"],
                    prompt_pair["question_left"],
                    request_kwargs,
                ),
                daemon=True,
            ),
            Thread(
                target=_run_side,
                args=(
                    "right",
                    q,
                    client,
                    model.model,
                    prompt_pair["system_prompt_right"],
                    prompt_pair["question_right"],
                    request_kwargs,
                ),
                daemon=True,
            ),
        ]
        for thread in threads:
            thread.start()

        done: set[Side] = set()
        outputs: dict[Side, dict] = {}
        while len(done) < 2:
            try:
                event = q.get(timeout=0.2)
            except Empty:
                continue
            event_name = event.pop("event")
            side = event.get("side")
            if event_name == "side_done" and side in {"left", "right"}:
                done.add(side)
                outputs[side] = event["output"]
                yield _line(f"{side}_done", event)
            elif event_name == "side_error" and side in {"left", "right"}:
                done.add(side)
                outputs[side] = event["output"]
                yield _line("error", event)
                yield _line(f"{side}_done", event)
            else:
                yield _line(event_name, event)

        evaluation = _evaluate_outputs(
            reference_left=prompt_pair["reference_left"],
            reference_right=prompt_pair["reference_right"],
            answer_left=outputs.get("left", {}).get("text", ""),
            answer_right=outputs.get("right", {}).get("text", ""),
            comparison_type=prompt_pair["comparison_type"],
            answer_extraction_left=prompt_pair["answer_extraction_left"],
            answer_extraction_right=prompt_pair["answer_extraction_right"],
            answer_format_left=prompt_pair["answer_format_left"],
            answer_format_right=prompt_pair["answer_format_right"],
        )
        yield _line("evaluation", evaluation)
        yield _line("done", {})

    return StreamingResponse(generate(), media_type="application/x-ndjson")


def evaluate_chat(body: ChatEvaluationRequest) -> dict:
    return _evaluate_outputs(
        reference_left=body.reference_answer,
        reference_right=body.reference_answer,
        answer_left=body.answer_left,
        answer_right=body.answer_right,
        comparison_type=body.comparison_type,
        answer_extraction_left=body.answer_extraction,
        answer_extraction_right=body.answer_extraction,
    )


def _load_pair(
    benchmark: str, modulation: str, seed: int
) -> tuple[src.Benchmark, src.Benchmark]:
    try:
        return load_pair(benchmark, modulation, seed, get_benchmark_path())
    except ChatSampleError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


def _resolve_model(
    registry,
    provider_name: str,
    model_name: str,
) -> tuple[ProviderConfig, ModelConfig]:
    if provider_name not in registry.providers:
        raise HTTPException(
            status_code=422, detail=f"Unknown provider '{provider_name}'."
        )
    try:
        model = registry.resolve_models(provider_name, [model_name])[0]
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return registry.providers[provider_name], model


def _resolve_prompt_pair(body: ChatRunRequest) -> dict:
    if body.benchmark is not None and body.sample_index is not None:
        plain, modulated = _load_pair(
            body.benchmark, body.comparison_modulation, body.seed
        )
        total = min(len(plain), len(modulated))
        if body.sample_index >= total:
            raise HTTPException(
                status_code=404,
                detail=f"Sample index {body.sample_index} is outside the paired benchmark size {total}.",
            )
        plain_sample = plain[body.sample_index]
        modulated_sample = modulated[body.sample_index]
        reference_override = body.reference_answer if body.reference_answer else None
        return {
            "question_left": body.question or render_prompt(plain_sample),
            "question_right": body.modulated_question or render_prompt(modulated_sample),
            "reference_left": reference_override or plain_sample.answer,
            "reference_right": reference_override or modulated_sample.answer,
            "answer_format_left": plain_sample.answer_format,
            "answer_format_right": modulated_sample.answer_format,
            "system_prompt_left": (
                body.system_prompt_left or body.system_prompt or plain.system_prompt
            ),
            "system_prompt_right": (
                body.system_prompt_right or body.system_prompt or modulated.system_prompt
            ),
            "comparison_type": plain.comparison_type,
            "answer_extraction_left": plain.answer_extraction,
            "answer_extraction_right": modulated.answer_extraction,
        }

    if not body.question or not body.question.strip():
        raise HTTPException(
            status_code=422,
            detail="Custom chat runs require a question.",
        )
    question_right = body.modulated_question or body.question
    default_system_prompt = "Answer the user's question."
    system_prompt_left = (
        body.system_prompt_left or body.system_prompt or default_system_prompt
    )
    system_prompt_right = (
        body.system_prompt_right or body.system_prompt or system_prompt_left
    )
    return {
        "question_left": body.question,
        "question_right": question_right,
        "reference_left": body.reference_answer,
        "reference_right": body.reference_answer,
        "system_prompt_left": system_prompt_left,
        "system_prompt_right": system_prompt_right,
        "comparison_type": "equals",
        "answer_extraction_left": "none",
        "answer_extraction_right": "none",
        "answer_format_left": None,
        "answer_format_right": None,
    }


def _run_side(
    side: Side,
    q: Queue[dict],
    client: ModelClient,
    model: str,
    system_prompt: str,
    question: str,
    request_kwargs: dict,
) -> None:
    start = time()
    content_parts: list[str] = []
    thinking_parts: list[str] = []
    try:
        for chunk in client.stream_generate(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question},
            ],
            **request_kwargs,
        ):
            if chunk.content:
                content_parts.append(chunk.content)
                q.put({"event": f"{side}_delta", "side": side, "delta": chunk.content})
            if chunk.thinking:
                thinking_parts.append(chunk.thinking)
                q.put(
                    {
                        "event": f"{side}_thinking_delta",
                        "side": side,
                        "delta": chunk.thinking,
                    }
                )
            if chunk.done:
                response = chunk.response or ChatResponse(
                    content="".join(content_parts)
                )
                q.put(
                    {
                        "event": "side_done",
                        "side": side,
                        "output": _output_payload(response, time() - start),
                    }
                )
                return
    except Exception as exc:
        error = classify_provider_error(exc)
        q.put(
            {
                "event": "side_error",
                "side": side,
                "message": error.message,
                "output": {
                    "text": "".join(content_parts),
                    "thinking": "".join(thinking_parts),
                    "time": time() - start,
                    "prompt_tokens": None,
                    "completion_tokens": None,
                    "total_tokens": None,
                    "reasoning_tokens": None,
                    "error_type": error.type,
                    "error_message": error.message,
                    "error_details": error.details_json(),
                },
            }
        )


def _output_payload(response: ChatResponse, elapsed: float) -> dict:
    return {
        "text": response.content,
        "thinking": response.thinking,
        "time": elapsed,
        "prompt_tokens": response.prompt_tokens,
        "completion_tokens": response.completion_tokens,
        "total_tokens": response.total_tokens,
        "reasoning_tokens": response.reasoning_tokens,
        "error_type": None,
        "error_message": None,
        "error_details": None,
    }


def _evaluate_outputs(
    *,
    reference_left: str | None,
    reference_right: str | None,
    answer_left: str,
    answer_right: str,
    comparison_type: Literal["equals", "contains"],
    answer_extraction_left: AnswerExtraction = "none",
    answer_extraction_right: AnswerExtraction = "none",
    answer_format_left: ExpectedAnswerFormat | None = None,
    answer_format_right: ExpectedAnswerFormat | None = None,
) -> dict:
    left_correct = (
        compare_answers(
            reference_left,
            answer_left,
            comparison_type=comparison_type,
            answer_extraction=answer_extraction_left,
            expected_format=answer_format_left,
        )
        if reference_left
        else None
    )
    right_correct = (
        compare_answers(
            reference_right,
            answer_right,
            comparison_type=comparison_type,
            answer_extraction=answer_extraction_right,
            expected_format=answer_format_right,
        )
        if reference_right
        else None
    )
    return {
        "left_correct": left_correct,
        "right_correct": right_correct,
        "error": None,
    }



def _line(event: str, payload: dict[str, Any]) -> str:
    return json.dumps({"event": event, **payload}, ensure_ascii=True) + "\n"
