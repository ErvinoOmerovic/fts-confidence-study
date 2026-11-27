from __future__ import annotations

from collections import namedtuple
from dataclasses import dataclass
from os import PathLike
from pathlib import Path
from time import time
from typing import Any, Generator, Iterator, Literal, Optional, Self, get_args, overload

from datasets import Dataset

from ..clock import timestamp
from ..database import connect_to_benchmark_database
from ..formatting import NestedText
from ..models import ModelClient, OllamaModelClient
from ..evaluation.answers import AnswerExtraction, compare_answers
from ..evaluation.errors import classify_provider_error, classify_result_error
from .names import DEFAULT_SEED, sanitize_modulation_name, variant_seed
from .sample import (
    REQUIRED_COLUMNS,
    SAMPLE_FEATURES,
    Sample,
    options_from_json,
    options_to_json,
    render_prompt,
    samples_to_dataset,
)
from ..view import View


FilePath = str | PathLike

Result = namedtuple(
    "Result",
    (
        "truth",
        "prediction",
        "correct",
        "time",
        "question",
        "thoughts",
        "prompt_tokens",
        "completion_tokens",
        "total_tokens",
        "reasoning_tokens",
        "error_type",
        "error_message",
        "error_details",
    ),
    defaults=(None, None, None, None, None, None, None),
)
ComparisonType = Literal["equals", "contains"]


@dataclass(frozen=True)
class LLMJudgeConfig:
    enabled: bool = False
    judge: str | None = None
    provider: str | None = None
    model: str | None = None
    save_output: bool = True

    @classmethod
    def from_dict(cls, raw: object | None) -> Self:
        if not raw:
            return cls()
        if not isinstance(raw, dict):
            raise ValueError("llm_judge must be a TOML table/object.")

        enabled = bool(raw.get("enabled", False))
        judge = raw.get("judge")
        if judge == "":
            judge = None
        provider = raw.get("provider")
        model = raw.get("model")
        save_output = bool(raw.get("save_output", True))
        if enabled and not judge and (not provider or not model):
            raise ValueError(
                "Enabled llm_judge requires either 'judge' or both 'provider' and 'model'."
            )

        return cls(
            enabled=enabled,
            judge=judge,
            provider=provider,
            model=model,
            save_output=save_output,
        )

    def to_dict(self) -> dict:
        return {
            "enabled": self.enabled,
            "judge": self.judge,
            "provider": self.provider,
            "model": self.model,
            "save_output": self.save_output,
        }


def _check_name(name: str):
    if len(set('\\/:*?"<>| ').intersection(name)) > 0:
        raise ValueError(
            f"Benchmark name needs to be directory-friendly, but got '{name}'."
        )


def _check_features(dataset: Dataset):
    features = set(dataset.features)
    if not REQUIRED_COLUMNS <= features or not features <= set(SAMPLE_FEATURES):
        raise ValueError(
            f"Dataset must contain question and answer columns and optionally {set(SAMPLE_FEATURES) - REQUIRED_COLUMNS}, but got '{features}'. Have you used convert_dataset?"
        )


def _check_literal(option: str, LiteralType: Any):
    if option not in get_args(LiteralType):
        raise ValueError(f"Invalid option '{option}'. Must be one of {get_args(LiteralType)}")


@overload
def _get_id(
    path: str | Path,
    name: str,
    modulation: str,
    system_prompt: Optional[str] = None,
    comparison_type: Optional[ComparisonType] = None,
    answer_extraction: Optional[AnswerExtraction] = None,
    allow_multiple: Literal[False] = ...,
    prefer_latest: bool = ...,
    *,
    seed: int = ...,
) -> int: ...


@overload
def _get_id(
    path: str | Path,
    name: str,
    modulation: str,
    system_prompt: Optional[str] = None,
    comparison_type: Optional[ComparisonType] = None,
    answer_extraction: Optional[AnswerExtraction] = None,
    allow_multiple: Literal[True] = ...,
    prefer_latest: bool = ...,
    *,
    seed: int = ...,
) -> tuple[int, ...]: ...


def _get_id(
    path: str | Path,
    name: str,
    modulation: str,
    system_prompt: Optional[str] = None,
    comparison_type: Optional[ComparisonType] = None,
    answer_extraction: Optional[AnswerExtraction] = None,
    allow_multiple: bool = False,
    prefer_latest: bool = False,
    *,
    seed: int = DEFAULT_SEED,
) -> int | tuple[int, ...]:
    con, cur = connect_to_benchmark_database(path)
    modulation = sanitize_modulation_name(modulation)
    seed = variant_seed(modulation, seed)

    query = "SELECT id FROM benchmarks WHERE name = ? AND modulation = ? AND seed = ?"
    params: tuple[object, ...] = (name, modulation, seed)

    if system_prompt is not None:
        query = query + " AND system_prompt = ?"
        params = params + (system_prompt,)

    if comparison_type is not None:
        query = query + " AND comparison_type = ?"
        params = params + (comparison_type,)
    if answer_extraction is not None:
        query = query + " AND answer_extraction = ?"
        params = params + (answer_extraction,)
    query = query + " ORDER BY creation_date DESC, id DESC"

    res_id: list[tuple[int]] = cur.execute(query, params).fetchall()
    con.close()

    if len(res_id) == 0:
        properties: dict[str, object] = {
            "name": name,
            "modulation": modulation,
            "seed": seed,
        }
        if system_prompt is not None:
            properties["system_prompt"] = system_prompt
        if comparison_type is not None:
            properties["comparison_type"] = comparison_type
        if answer_extraction is not None:
            properties["answer_extraction"] = answer_extraction
        raise ValueError(f"No benchmark found with the given properties: {properties}")

    if allow_multiple:
        return sum(res_id, start=())

    if len(res_id) > 1:
        if prefer_latest:
            return res_id[0][0]
        error = ValueError(f"Could not identify benchmark from these IDs: {sum(res_id, start=())}")
        if system_prompt is None:
            error.add_note("Consider supplying the system prompt to narrow things down")
        if comparison_type is None:
            error.add_note("Consider supplying the comparison type to narrow things down")
        if answer_extraction is None:
            error.add_note("Consider supplying the answer extraction to narrow things down")
        raise error

    return res_id[0][0]


def format_benchmark_listings(path: str | Path) -> str:
    """Lists available benchmark variants stored in the benchmark database."""
    con, cur = connect_to_benchmark_database(path)
    res = cur.execute(
        """
        SELECT name, modulation, seed, system_prompt, comparison_type, answer_extraction
        FROM benchmarks
        ORDER BY name, modulation, seed
        """
    ).fetchall()
    con.close()

    listing = NestedText(
        force_depth=2,
        names=[
            "Name",
            "Modulation",
            "Seed",
            "System prompt",
            "Comparison type",
            "Answer extraction",
        ],
    )

    for properties in res:
        if properties[1] == "":
            properties = properties[:1] + ("plain",) + properties[2:]
        listing.add(*properties)

    return str(listing)


class Benchmark:
    @overload
    def __init__(
        self,
        name: str,
        dataset: Dataset | View[Dataset],
        system_prompt: str,
        comparison_type: ComparisonType = "equals",
        llm_judge: LLMJudgeConfig | dict | None = None,
        answer_extraction: AnswerExtraction = "none",
    ) -> None: ...

    @overload
    def __init__(
        self,
        name: str,
        dataset: Dataset | View[Dataset],
        system_prompt: str,
        comparison_type: ComparisonType = "equals",
        llm_judge: LLMJudgeConfig | dict | None = None,
        answer_extraction: AnswerExtraction = "none",
        _modulation: str = "",
        *,
        seed: int = DEFAULT_SEED,
    ) -> None: ...

    def __init__(
        self,
        name: str,
        dataset: Dataset | View[Dataset],
        system_prompt: str,
        comparison_type: ComparisonType = "equals",
        llm_judge: LLMJudgeConfig | dict | None = None,
        answer_extraction: AnswerExtraction = "none",
        _modulation: str = "",
        *,
        seed: int = DEFAULT_SEED,
    ) -> None:
        _check_name(name)
        _check_literal(comparison_type, ComparisonType)
        _check_literal(answer_extraction, AnswerExtraction)

        self.name = name
        self.dataset = View(dataset) if not isinstance(dataset, View) else dataset  # type: ignore
        _check_features(self.dataset.data)

        self.system_prompt = system_prompt
        self.comparison_type: ComparisonType = comparison_type
        self.answer_extraction: AnswerExtraction = answer_extraction

        if isinstance(llm_judge, LLMJudgeConfig):
            self.llm_judge = llm_judge
        else:
            self.llm_judge = LLMJudgeConfig.from_dict(llm_judge)

        self.modulation = sanitize_modulation_name(_modulation)
        if variant_seed(self.modulation, seed) != seed:
            raise ValueError(f"Plain benchmarks must use seed {DEFAULT_SEED}, but got {seed}.")
        self.seed = seed

    @classmethod
    def IsBenchmark(
        cls,
        name: str,
        path: str | Path,
        modulation: str = "",
        system_prompt: Optional[str] = None,
        comparison_type: Optional[ComparisonType] = None,
        answer_extraction: Optional[AnswerExtraction] = None,
        *,
        seed: int = DEFAULT_SEED,
    ) -> bool:
        """Checks if the given parameters point to a benchmark in the database."""
        try:
            _get_id(
                path,
                name,
                modulation,
                system_prompt,
                comparison_type,
                answer_extraction,
                allow_multiple=True,
                seed=seed,
            )
        except ValueError:
            return False
        return True

    @classmethod
    def Load(
        cls,
        name: str,
        path: str | Path,
        modulation: str = "",
        system_prompt: Optional[str] = None,
        comparison_type: Optional[ComparisonType] = None,
        answer_extraction: Optional[AnswerExtraction] = None,
        *,
        seed: int = DEFAULT_SEED,
        prefer_latest: bool = False,
    ) -> Self:
        """Load a benchmark, optionally preferring its newest matching variant.

        ``seed`` selects the variant's modulation seed and is ignored for plain benchmarks.
        """
        id_ = _get_id(
            path,
            name,
            modulation,
            system_prompt,
            comparison_type,
            answer_extraction,
            prefer_latest=prefer_latest,
            seed=seed,
        )

        con, cur = connect_to_benchmark_database(path)
        row = cur.execute(
            """
            SELECT system_prompt, comparison_type, modulation, llm_judge, answer_extraction, seed
            FROM benchmarks
            WHERE id = ?
            """,
            (id_,),
        ).fetchone()
        (
            system_prompt_loaded,
            comparison_type_loaded,
            modulation_loaded,
            llm_judge_raw,
            answer_extraction_loaded,
            seed_loaded,
        ) = row

        bm_entries = cur.execute(
            """
            SELECT question, answer, options, options_header
            FROM benchmark_entries WHERE bm_id = ? ORDER BY id
            """,
            (id_,),
        ).fetchall()
        con.close()

        dataset = samples_to_dataset(
            [
                Sample.from_row(
                    {
                        "question": question,
                        "answer": answer,
                        "options": options_from_json(options),
                        "options_header": options_header,
                    }
                )
                for question, answer, options, options_header in bm_entries
            ]
        )

        llm_judge = None
        if llm_judge_raw:
            import json

            llm_judge = json.loads(llm_judge_raw)

        return cls(
            name=name,
            dataset=dataset,
            system_prompt=system_prompt_loaded,
            comparison_type=comparison_type_loaded,
            llm_judge=llm_judge,
            answer_extraction=answer_extraction_loaded,
            _modulation=modulation_loaded,
            seed=seed_loaded,
        )

    def __len__(self) -> int:
        return len(self.dataset)

    @overload
    def __getitem__(self, i: int) -> Sample: ...

    @overload
    def __getitem__(self, i: slice) -> "Benchmark": ...

    def __getitem__(self, i: int | slice) -> "Sample | Benchmark":
        if isinstance(i, slice):
            return Benchmark(
                self.name,
                self.dataset[i],
                self.system_prompt,
                self.comparison_type,
                self.llm_judge,
                self.answer_extraction,
                self.modulation,
                seed=self.seed,
            )

        return Sample.from_row(self.dataset[i])

    def __iter__(self) -> Generator[Sample, None, None]:
        for i in range(len(self)):
            yield self[i]

    def is_correct(self, sample: Sample, prediction: str) -> bool:
        """Deterministically compare a model response to the sample's answer."""
        return compare_answers(
            sample.answer,
            prediction,
            comparison_type=self.comparison_type,
            answer_extraction=self.answer_extraction,
            expected_format=sample.answer_format,
        )

    def evaluate_model(
        self,
        model_name: str,
        client: ModelClient | None = None,
        track_format_errors: bool = True,
        track_provider_errors: bool = True,
        sample_indices: set[int] | None = None,
        **kwargs,
    ) -> Iterator[Result]:
        client = OllamaModelClient() if client is None else client

        for sample_index in range(len(self)):
            if sample_indices is not None and sample_index not in sample_indices:
                continue

            yield self.evaluate_sample(
                model_name,
                sample_index,
                client=client,
                track_format_errors=track_format_errors,
                track_provider_errors=track_provider_errors,
                **kwargs,
            )

    def evaluate_sample(
        self,
        model_name: str,
        sample_index: int,
        client: ModelClient | None = None,
        track_format_errors: bool = True,
        track_provider_errors: bool = True,
        **kwargs,
    ) -> Result:
        """Evaluate one sample so callers can schedule requests concurrently."""
        client = OllamaModelClient() if client is None else client
        sample = self[sample_index]
        question = render_prompt(sample)
        answer = sample.answer

        start_time = time()
        try:
            res = client.generate(
                model=model_name,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": question},
                ],
                **kwargs,
            )
        except Exception as exc:
            end_time = time()
            if not track_provider_errors:
                raise
            provider_error = classify_provider_error(exc)
            return Result(
                truth=answer,
                prediction="",
                correct=False,
                time=end_time - start_time,
                question=question,
                thoughts="",
                error_type=provider_error.type,
                error_message=provider_error.message,
                error_details=provider_error.details_json(),
            )

        end_time = time()
        content = res.content
        result_error = classify_result_error(
            answer,
            content,
            track_format_errors=track_format_errors,
            answer_extraction=self.answer_extraction,
            expected_format=sample.answer_format,
        )

        return Result(
            truth=answer,
            prediction=content,
            correct=self.is_correct(sample, content),
            time=end_time - start_time,
            question=question,
            thoughts=res.thinking,
            prompt_tokens=res.prompt_tokens,
            completion_tokens=res.completion_tokens,
            total_tokens=res.total_tokens,
            reasoning_tokens=res.reasoning_tokens,
            error_type=result_error.type if result_error else None,
            error_message=result_error.message if result_error else None,
            error_details=result_error.details_json() if result_error else None,
        )

    def save(self, path: str | Path) -> None:
        """
        Saves the benchmark to a database. If there is already a benchmark with the same properties in the database,
        that one is overwritten and its entries deleted.
        """
        import json

        con, cur = connect_to_benchmark_database(path)
        identity = (
            self.name,
            self.system_prompt,
            self.modulation,
            self.comparison_type,
            self.seed,
        )
        properties = (
            self.name,
            self.system_prompt,
            self.modulation,
            self.comparison_type,
            self.seed,
            self.answer_extraction,
        )

        res_id = cur.execute(
            """
            SELECT id FROM benchmarks WHERE
            name = ?
            AND system_prompt = ?
            AND modulation = ?
            AND comparison_type = ?
            AND seed = ?
            """,
            identity,
        ).fetchone()

        llm_judge = json.dumps(self.llm_judge.to_dict())
        if res_id is not None:
            cur.execute("DELETE FROM benchmark_entries WHERE bm_id = ?", (res_id[0],))
            cur.execute(
                """
                UPDATE benchmarks
                SET creation_date = ?, llm_judge = ?, answer_extraction = ?
                WHERE id = ?
                """,
                (timestamp(), llm_judge, self.answer_extraction, res_id[0]),
            )
        else:
            cur.execute(
                """
                INSERT INTO benchmarks (
                    name, system_prompt, modulation, comparison_type, seed,
                    answer_extraction, creation_date, llm_judge
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                properties + (timestamp(), llm_judge),
            )
            res_id = cur.execute("SELECT last_insert_rowid() FROM benchmarks").fetchone()

        bm_id = res_id[0]
        for i, sample in enumerate(self, start=1):
            row = sample.to_row()
            cur.execute(
                """
                INSERT INTO benchmark_entries (
                    bm_id, id, question, answer, options, options_header
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    bm_id,
                    i,
                    sample.question,
                    sample.answer,
                    options_to_json(sample.options),
                    row["options_header"],
                ),
            )

        con.commit()
        con.close()
