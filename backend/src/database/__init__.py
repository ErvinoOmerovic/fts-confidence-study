"""Database connection and schema-initialization APIs."""

from .benchmarks import benchmark_database_path, connect_to_benchmark_database
from .results import connect_to_database, connect_to_result_database
from .results_repository import (
    DatabaseSchemaError,
    DatabaseUnavailableError,
    append_debug_event,
    check_database,
    delete_run,
    get_available,
    get_debug_events,
    get_recent_runs,
    get_result_detail,
    get_results,
    get_results_for_retry,
    list_runs,
    get_run,
    review_result,
)
from .run_chains import (
    create_run_chain,
    delete_run_chain,
    get_run_chain,
    list_run_chains,
    update_run_chain,
)
from .run_jobs import list_run_jobs, save_run_job
from .run_templates import create_run_template, delete_run_template, list_run_templates

__all__ = [
    "benchmark_database_path",
    "connect_to_benchmark_database",
    "connect_to_database",
    "connect_to_result_database",
    "DatabaseSchemaError",
    "DatabaseUnavailableError",
    "append_debug_event",
    "check_database",
    "delete_run",
    "get_available",
    "get_debug_events",
    "get_recent_runs",
    "get_result_detail",
    "get_results",
    "get_results_for_retry",
    "list_runs",
    "get_run",
    "review_result",
    "create_run_chain",
    "delete_run_chain",
    "get_run_chain",
    "list_run_chains",
    "update_run_chain",
    "list_run_jobs",
    "save_run_job",
    "create_run_template",
    "delete_run_template",
    "list_run_templates",
]
