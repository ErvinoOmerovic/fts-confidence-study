"""Filesystem locations required by evaluation application services."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class EvaluationPaths:
    benchmark_path: Path
    database_path: Path
    model_config_path: Path
    judge_config_path: Path
