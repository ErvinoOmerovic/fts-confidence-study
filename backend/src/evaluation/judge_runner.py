from collections.abc import Callable, Iterable
from dataclasses import dataclass

from src.benchmarks.benchmark import Benchmark, Result
from src.models import (
    ModelClient,
    ModelConfig,
    ModelRegistry,
    ProviderConfig,
    pull_model,
)

from .judge import evaluate_with_llm_judge
from .judge_config import JudgeRegistry


CreateModelClient = Callable[[ProviderConfig], ModelClient]
CreateRequestKwargs = Callable[[ProviderConfig, ModelConfig], dict]


@dataclass(frozen=True)
class JudgeEvaluation:
    correct: bool
    used: bool = False
    judge_correct: bool | None = None
    evaluation: str | None = None
    reasoning_tokens: int | None = None
    error: str | None = None


class LLMJudgeRunner:
    def __init__(
        self,
        *,
        registry: ModelRegistry,
        create_model_client: CreateModelClient,
        create_request_kwargs: CreateRequestKwargs,
        judge_registry: JudgeRegistry | None = None,
    ) -> None:
        self.registry = registry
        self.judge_registry = judge_registry or JudgeRegistry(judges={})
        self.create_model_client = create_model_client
        self.create_request_kwargs = create_request_kwargs
        self._clients: dict[str, ModelClient] = {}

    def pull_required_models(self, benchmarks: Iterable[Benchmark]) -> bool:
        required_models = self.required_pull_models(benchmarks)
        for provider_name, model_name in sorted(required_models):
            provider = self.registry.providers[provider_name]
            pull_model(provider, model_name)
        return bool(required_models)

    def required_pull_models(
        self, benchmarks: Iterable[Benchmark]
    ) -> set[tuple[str, str]]:
        required_models: set[tuple[str, str]] = set()
        for benchmark in benchmarks:
            if not benchmark.llm_judge.enabled:
                continue
            provider, model = self.resolve_model(benchmark)
            if provider.type == "ollama" and provider.pull:
                required_models.add((provider.name, model.model))
        return required_models

    def evaluate_result(
        self,
        *,
        benchmark: Benchmark,
        result: Result,
        skip_provider_errors: bool = False,
    ) -> JudgeEvaluation:
        if not benchmark.llm_judge.enabled:
            return JudgeEvaluation(correct=result.correct)
        if skip_provider_errors and result.error_type == "provider_error":
            return JudgeEvaluation(correct=result.correct)

        provider, model = self.resolve_model(benchmark)
        system_prompt = self.resolve_system_prompt(benchmark)
        client = self._client(provider)
        request_kwargs = self.create_request_kwargs(provider, model)
        judge_result = evaluate_with_llm_judge(
            client=client,
            model=model.model,
            question=result.question,
            reference_answer=result.truth,
            candidate_answer=result.prediction,
            system_prompt=system_prompt,
            **request_kwargs,
        )
        if benchmark.llm_judge.save_output:
            return JudgeEvaluation(
                correct=judge_result.correct,
                used=True,
                judge_correct=judge_result.correct,
                evaluation=judge_result.evaluation,
                reasoning_tokens=judge_result.reasoning_tokens,
            )
        return JudgeEvaluation(
            correct=judge_result.correct,
            used=True,
            judge_correct=judge_result.correct,
        )

    def evaluate_result_safely(
        self,
        *,
        benchmark: Benchmark,
        result: Result,
        skip_provider_errors: bool = False,
    ) -> JudgeEvaluation:
        """Evaluate one result without allowing a judge failure to abort its run."""
        try:
            return self.evaluate_result(
                benchmark=benchmark,
                result=result,
                skip_provider_errors=skip_provider_errors,
            )
        except Exception as exc:
            message = str(exc).strip() or exc.__class__.__name__
            used = benchmark.llm_judge.enabled and not (
                skip_provider_errors and result.error_type == "provider_error"
            )
            return JudgeEvaluation(correct=result.correct, used=used, error=message)

    def resolve_model(self, benchmark: Benchmark) -> tuple[ProviderConfig, ModelConfig]:
        judge = benchmark.llm_judge
        if not judge.enabled:
            raise ValueError("LLM judge is not fully configured.")
        if judge.judge is not None:
            definition = self.judge_registry.resolve(judge.judge)
            provider_name = definition.provider
            model_name = definition.model
        elif judge.provider is not None and judge.model is not None:
            provider_name = judge.provider
            model_name = judge.model
        else:
            raise ValueError("LLM judge is not fully configured.")

        provider = self.registry.providers[provider_name]
        model = self.registry.resolve_models(provider_name, [model_name])[0]
        return provider, model

    def resolve_system_prompt(self, benchmark: Benchmark) -> str:
        judge = benchmark.llm_judge
        if judge.judge is None:
            from .judge import JUDGE_SYSTEM_PROMPT

            return JUDGE_SYSTEM_PROMPT
        return self.judge_registry.resolve(judge.judge).system_prompt

    def _client(self, provider: ProviderConfig) -> ModelClient:
        client = self._clients.get(provider.name)
        if client is None:
            client = self.create_model_client(provider)
            self._clients[provider.name] = client
        return client
