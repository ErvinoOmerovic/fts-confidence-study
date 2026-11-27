from pathlib import Path
import os

from dotenv import load_dotenv


BACKEND_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATABASE_PATH = BACKEND_ROOT / "output" / "results.db"
DEFAULT_MODEL_CONFIG_PATH = BACKEND_ROOT / "config" / "models.toml"
DEFAULT_JUDGE_CONFIG_PATH = BACKEND_ROOT / "config" / "judges.toml"
DEFAULT_BENCHMARK_PATH = BACKEND_ROOT / "output" / "benchmarks.db"


def _resolve_database_path(raw_path: str | None) -> Path:
    if not raw_path:
        return DEFAULT_DATABASE_PATH

    path = Path(raw_path).expanduser()
    if not path.is_absolute():
        path = BACKEND_ROOT / path

    return path.resolve()


def get_database_path() -> Path:
    load_dotenv(BACKEND_ROOT / ".env")
    return _resolve_database_path(os.getenv("PRISM_DATABASE_PATH"))


def get_model_config_path() -> Path:
    return DEFAULT_MODEL_CONFIG_PATH


def get_judge_config_path() -> Path:
    return DEFAULT_JUDGE_CONFIG_PATH


def get_benchmark_path() -> Path:
    return DEFAULT_BENCHMARK_PATH


def diagnostics_logging_enabled() -> bool:
    """Return whether captured diagnostic events should be persisted."""
    load_dotenv(BACKEND_ROOT / ".env")
    return os.getenv("PRISM_DIAGNOSTICS_ENABLED", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
