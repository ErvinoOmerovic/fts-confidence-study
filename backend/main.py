import argparse
from pathlib import Path
from typing import Sequence

import uvicorn
from dotenv import load_dotenv

from src import format_benchmark_listings
from src.benchmarks.names import DEFAULT_SEED
from src.cli.benchmarks import create_benchmarks_from_config
from src.cli.evaluate import run_evaluation
from src.models import format_registry_listing, load_model_registry


BACKEND_ROOT = Path(__file__).resolve().parent
DEFAULT_BENCHMARK_CONFIG = BACKEND_ROOT / "config" / "benchmarks.toml"
DEFAULT_MODEL_CONFIG = BACKEND_ROOT / "config" / "models.toml"
DEFAULT_BENCHMARK_PATH = BACKEND_ROOT / "output" / "benchmarks.db"
DEFAULT_RESULT_PATH = BACKEND_ROOT / "output" / "results.db"
DEFAULT_STATUS_PATH = BACKEND_ROOT / "output" / "status.log"


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError(f"must be a positive integer, but got {value}")
    return number


def add_server_parser(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser("server", help="Start the backend API server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8000, type=int)
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Reload the server when source files change",
    )


def add_benchmark_parser(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser(
        "benchmark", help="Create benchmark datasets and modulations"
    )
    parser.add_argument(
        "--benchmarks",
        nargs="+",
        required=True,
        metavar="ITEM",
        help="List of benchmark names",
    )
    parser.add_argument(
        "--modulations",
        nargs="*",
        default=[],
        metavar="ITEM",
        help="Modulations to create in addition to the plain benchmark",
    )
    parser.add_argument("-n", type=positive_int, default=None, metavar="", help="Maximum dataset length (default: None)")
    parser.add_argument("--seeds", nargs="+", type=int, default=[DEFAULT_SEED], metavar="ITEM", help=f"List of seeds for all modulations (default: {DEFAULT_SEED})")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Recreate benchmark variants that already exist",
    )
    parser.add_argument("--config", default=DEFAULT_BENCHMARK_CONFIG, metavar="", help=f"Path to the benchmark config file (default: {DEFAULT_BENCHMARK_CONFIG.relative_to(BACKEND_ROOT)})")
    parser.add_argument("--path", default=DEFAULT_BENCHMARK_PATH, metavar="", help=f"Path to the benchmark database (default: {DEFAULT_BENCHMARK_PATH.relative_to(BACKEND_ROOT)})")


def add_evaluate_parser(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser("evaluate", help="Run an evaluation")
    parser.add_argument("--provider", default="ollama", metavar = "", help="Model provider from config/models.toml")
    parser.add_argument("--models", nargs="+", required=True, metavar = "ITEM", help="List of model names for the selected provider")
    parser.add_argument("--benchmarks", nargs="+", required=True, metavar = "ITEM", help="List of benchmark names")
    parser.add_argument("--modulations", nargs="+", required=True, metavar = "ITEM", help="List of modulation names")
    parser.add_argument("--seeds", nargs="+", type=int, default=[DEFAULT_SEED], metavar = "ITEM", help=f"List of modulation seeds; ignored by plain benchmarks (default: {DEFAULT_SEED})")
    parser.add_argument("--answer-extraction", choices=["none", "last_line", "whole"], default=None, help="Select a benchmark answer-extraction variant (default: not selected)")
    parser.add_argument("-n", type=positive_int, default=None, metavar = "", help="Maximum dataset length (default: None)")
    parser.add_argument("--start", type=int, default=0, metavar="", help="Dataset start index (default: 0)")
    parser.add_argument("--path", default=DEFAULT_RESULT_PATH, metavar = "", help=f"Path to the result database (default: {DEFAULT_RESULT_PATH.relative_to(BACKEND_ROOT)})")
    parser.add_argument("--benchmark-path", default=DEFAULT_BENCHMARK_PATH, metavar = "", help=f"Path to the benchmark database (default: {DEFAULT_BENCHMARK_PATH.relative_to(BACKEND_ROOT)})")
    parser.add_argument("--status-path", default=DEFAULT_STATUS_PATH, metavar = "", help=f"Path to the status output file (default: {DEFAULT_STATUS_PATH.relative_to(BACKEND_ROOT)})")
    parser.add_argument("--model-config", default=DEFAULT_MODEL_CONFIG, metavar = "", help=f"Path to the model/provider config file (default: {DEFAULT_MODEL_CONFIG.relative_to(BACKEND_ROOT)})")


def add_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--list-models", action="store_true", help="show a list of configured providers and models, then exit")
    parser.add_argument("--list-benchmarks", action="store_true", help="show a list of available benchmarks and their modulations, then exit")
    parser.add_argument("--model-config", default=DEFAULT_MODEL_CONFIG, metavar="", help=f"Path to the model/provider config file (default: {DEFAULT_MODEL_CONFIG.relative_to(BACKEND_ROOT)})")
    parser.add_argument("--benchmark-path", default=DEFAULT_BENCHMARK_PATH, metavar="", help=f"Path to the benchmark database (default: {DEFAULT_BENCHMARK_PATH.relative_to(BACKEND_ROOT)})")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="PRISM backend command line interface")
    subparsers = parser.add_subparsers(dest="command")
    add_server_parser(subparsers)
    add_benchmark_parser(subparsers)
    add_evaluate_parser(subparsers)

    add_flags(parser)
    return parser


def run_server(args: argparse.Namespace) -> None:
    uvicorn.run("src.api.app:app", host=args.host, port=args.port, reload=args.reload)


def create_benchmarks(args: argparse.Namespace) -> None:
    create_benchmarks_from_config(
        config_path=args.config,
        benchmarks_path=args.path,
        benchmarks=args.benchmarks,
        modulations=args.modulations,
        max_size=args.n,
        skip_existing=not args.overwrite,
        seeds=args.seeds,
    )


def evaluate(args: argparse.Namespace) -> None:
    registry = load_model_registry(args.model_config)

    if args.provider not in registry.providers:
        raise ValueError(
            f"Unknown provider '{args.provider}'. Available: {', '.join(registry.provider_names())}"
        )

    models = registry.resolve_models(args.provider, args.models)
    run_evaluation(
        provider_name     = args.provider,
        models            = models,
        benchmarks        = args.benchmarks,
        modulations       = args.modulations,
        seeds             = args.seeds,
        max_size          = args.n,
        result_path       = args.path,
        benchmark_path    = args.benchmark_path,
        status_path       = args.status_path,
        model_config_path = args.model_config,
        answer_extraction = args.answer_extraction,
        sample_start      = args.start,
    )


def main(argv: Sequence[str] | None = None) -> None:
    # load environment
    load_dotenv(BACKEND_ROOT / ".env")

    # parse arguments
    parser = build_parser()
    args = parser.parse_args(argv)

    # handle list-models flag
    if args.list_models:
        registry = load_model_registry(args.model_config)
        print(format_registry_listing(registry))
        return

    # handle list-benchmarks flag
    if args.list_benchmarks:
        print(format_benchmark_listings(args.benchmark_path))
        return

    # handle sub-commands
    match args.command:
        case "server":
            run_server(args)
            return
        case "benchmark":
            create_benchmarks(args)
            return
        case "evaluate":
            evaluate(args)
            return

    # if the interpreter reaches this part, no argument was given -> error
    parser.error("at least one argument is required")


if __name__ == "__main__":
    main()
