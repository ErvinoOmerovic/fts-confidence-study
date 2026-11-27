"""CLI adapter for the shared evaluation runner."""

import logging
from pathlib import Path

from tqdm import tqdm

from src.cli.output import LogWriter
from src.evaluation.answers import AnswerExtraction
from src.evaluation.runner import run_evaluation as run_evaluation_service
from src.models import ModelConfig


logging.basicConfig(level=25, format="%(message)s")
log = logging.getLogger(__name__)


def run_evaluation(
    provider_name: str,
    models: list[ModelConfig],
    benchmarks: list[str],
    modulations: list[str],
    max_size: int | None,
    result_path: str | Path,
    benchmark_path: str | Path,
    status_path: str | Path,
    model_config_path: str | Path,
    answer_extraction: AnswerExtraction | None = None,
    sample_start: int = 0,
    seeds: list[int] | None = None,
) -> None:
    """Run an evaluation with command-line logging and a status file."""
    log_writer = LogWriter(
        status_path,
        Benchmark=len(benchmarks),
        Modulation=len(modulations),
        Model=len(models),
        Progress=0,
    )
    current_total = 0
    progress_bar: tqdm | None = None

    def report(event: dict) -> None:
        nonlocal current_total, progress_bar
        match event["event"]:
            case "setup_started":
                log.log(25, event["message"])
            case "combination_started":
                if progress_bar is not None:
                    progress_bar.close()
                current_total = event["total"]
                progress_bar = tqdm(total=current_total, desc="      ", ncols=100)
                log.log(25, f"- Benchmark: {event['benchmark']}")
                log.log(25, f"  - Modulation: {event['modulation']} (seed {event['seed']})")
                log.log(25, f"    - Model: {event['model']}")
                log_writer.update_status(Benchmark=event["benchmark"])
                log_writer.update_status(
                    Modulation=f"{event['modulation']} (seed {event['seed']})"
                )
                log_writer.update_status(Model=event["model"])
                log_writer.change_size(Progress=current_total)
                log_writer.value["Progress"] = "0 %"
                log_writer.log()
            case "sample_completed":
                if progress_bar is not None:
                    progress_bar.update(1)
                percent = 100 * event["item"] / current_total if current_total else 100
                log_writer.update_status(Progress=f"{percent:.0f} %")
                log_writer.log()
            case "job_completed":
                if progress_bar is not None:
                    progress_bar.close()
                    progress_bar = None
                log.log(25, "Done!")
    try:
        log.log(25, "Running evaluation")
        run_evaluation_service(
            provider_name=provider_name,
            models=models,
            benchmarks=benchmarks,
            modulations=modulations,
            seeds=seeds,
            max_size=max_size,
            benchmark_path=benchmark_path,
            database_path=result_path,
            model_config_path=model_config_path,
            answer_extraction=answer_extraction,
            sample_start=sample_start,
            progress_callback=report,
        )
    finally:
        if progress_bar is not None:
            progress_bar.close()
        log_writer.close()
