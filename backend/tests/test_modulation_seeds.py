"""Modulation seeds: from the modulation functions to stored variants, runs and results."""

import inspect
import sqlite3

import pytest
from datasets import Dataset

import main
from src import Benchmark
from src.api.run_manager import create_modulation_variants
from src.chat.samples import load_pair
from src.cli import benchmarks as cli_benchmarks
from src.database import connect_to_result_database, get_results, list_runs
from src.evaluation import runner
from src.evaluation.judge_config import JudgeRegistry
from src.evaluation.paths import EvaluationPaths
from src.evaluation.run_catalog import discover_run_options
from src.evaluation.run_config import RunConfig, run_variants, validate_run_config
from src.models import ChatResponse, ModelClient
from src.models.config import ModelConfig, ModelRegistry, ProviderConfig
from src.modulations import Modulation, load_modulations, modulation_functions, modulation_registry


SEEDED_CONFIG = """
[[modulation]]
name = "seeded"
question = [{name = "tag_seed", args = {}}]
"""


def tag_seed(text: str, *, seed: int) -> str:
    return f"[{seed}]{text}"


@pytest.fixture
def seeded_registry(tmp_path, monkeypatch):
    """Replace the modulation configs with a single custom modulation that records its seed."""
    config_path = tmp_path / "modulations.toml"
    config_path.write_text(SEEDED_CONFIG)
    monkeypatch.setattr(modulation_registry, "CONFIG_PATH", config_path)
    monkeypatch.setattr(modulation_registry, "CUSTOM_CONFIG_PATH", tmp_path / "custom.toml")
    monkeypatch.setattr(modulation_functions, "tag_seed", tag_seed, raising=False)
    monkeypatch.setattr(
        modulation_functions, "__all__", [*modulation_functions.__all__, "tag_seed"]
    )
    return config_path


def make_benchmark(*questions: str) -> Benchmark:
    return Benchmark(
        "toy",
        Dataset.from_dict({"question": list(questions), "answer": ["A"] * len(questions)}),
        "system",
    )


def tagging_modulation(seed: int, name: str = "tagging") -> Modulation:
    return Modulation(name, question_fn=lambda text: f"[{seed}]{text}", seed=seed)


# ------------------------------------------------------------------ modulations


def test_every_modulation_function_requires_a_keyword_seed():
    for name in modulation_functions.__all__:
        parameter = inspect.signature(getattr(modulation_functions, name)).parameters["seed"]
        assert parameter.kind is inspect.Parameter.KEYWORD_ONLY, name
        assert parameter.default is inspect.Parameter.empty, name


def test_loaded_modulations_pass_their_seed_to_every_function(seeded_registry):
    modulation = load_modulations(7)["seeded"]

    modulated = modulation(make_benchmark("Q"))

    assert modulation.seed == 7
    assert modulated[0].question == "[7]Q"
    assert modulated.seed == 7


def test_seeds_must_not_be_configured(seeded_registry):
    seeded_registry.write_text(SEEDED_CONFIG.replace("args = {}", "args = {seed = 1}"))

    with pytest.raises(ValueError, match="must not configure a seed"):
        load_modulations(0)


def test_modulations_with_different_seeds_cannot_be_composed():
    with pytest.raises(ValueError, match="different seeds"):
        tagging_modulation(1, "first") * tagging_modulation(2, "second")

    composed = tagging_modulation(3, "first") * tagging_modulation(3, "second")
    assert composed.seed == 3


def test_modulation_cannot_extend_a_variant_with_another_seed():
    variant = tagging_modulation(1, "first")(make_benchmark("Q"))

    with pytest.raises(ValueError, match="seed"):
        tagging_modulation(2, "second")(variant)
    assert tagging_modulation(1, "second")(variant).modulation == "first_second"


def test_plain_benchmarks_always_use_the_default_seed():
    assert Modulation.PLAIN(5)(make_benchmark("Q")).seed == 0
    with pytest.raises(ValueError, match="Plain benchmarks"):
        Benchmark("toy", make_benchmark("Q").dataset, "system", seed=3)


# ------------------------------------------------------------------ storage


def test_variants_with_different_seeds_are_stored_side_by_side(tmp_path):
    plain = make_benchmark("Q")
    plain.save(tmp_path)
    for seed in (1, 2):
        tagging_modulation(seed)(plain).save(tmp_path)

    for seed in (1, 2):
        loaded = Benchmark.Load("toy", tmp_path, "tagging", seed=seed)
        assert loaded.seed == seed
        assert loaded[0].question == f"[{seed}]Q"
    assert not Benchmark.IsBenchmark("toy", tmp_path, "tagging", seed=3)
    # plain benchmarks don't depend on the seed
    assert Benchmark.Load("toy", tmp_path, seed=9)[0].question == "Q"


def test_saving_a_variant_again_only_replaces_the_same_seed(tmp_path):
    tagging_modulation(1)(make_benchmark("Q")).save(tmp_path)
    tagging_modulation(2)(make_benchmark("Q")).save(tmp_path)
    tagging_modulation(1)(make_benchmark("Other")).save(tmp_path)

    assert Benchmark.Load("toy", tmp_path, "tagging", seed=1)[0].question == "[1]Other"
    assert Benchmark.Load("toy", tmp_path, "tagging", seed=2)[0].question == "[2]Q"


def test_legacy_benchmarks_are_migrated_to_the_default_seed(tmp_path):
    con = sqlite3.connect(tmp_path / "benchmarks.db")
    con.executescript(
        """
        CREATE TABLE benchmarks (
            id INTEGER PRIMARY KEY NOT NULL, name TEXT NOT NULL, system_prompt TEXT NOT NULL,
            modulation TEXT NOT NULL, comparison_type TEXT NOT NULL,
            answer_extraction TEXT NOT NULL DEFAULT 'none', llm_judge TEXT, creation_date TEXT
        );
        CREATE TABLE benchmark_entries (
            bm_id INTEGER, id INTEGER NOT NULL, question TEXT NOT NULL, answer TEXT NOT NULL,
            options TEXT, options_header TEXT, PRIMARY KEY (bm_id, id)
        );
        INSERT INTO benchmarks VALUES (1, 'toy', 'system', 'tagging', 'equals', 'none', NULL, 'now');
        INSERT INTO benchmark_entries VALUES (1, 1, 'Q', 'A', NULL, NULL);
        """
    )
    con.commit()
    con.close()

    assert Benchmark.Load("toy", tmp_path, "tagging").seed == 0
    assert not Benchmark.IsBenchmark("toy", tmp_path, "tagging", seed=1)


# ------------------------------------------------------------------ benchmark CLI


def test_cli_creates_one_variant_per_seed(tmp_path, seeded_registry, monkeypatch):
    config_path = tmp_path / "benchmarks.toml"
    config_path.write_text(
        '[[benchmark]]\nname = "toy"\nds_hf = {path = "toy"}\nsystem_prompt = "system"\n'
    )
    monkeypatch.setattr(
        cli_benchmarks,
        "load_dataset",
        lambda path, **kwargs: Dataset.from_dict({"question": ["Q"], "answer": ["A"]}),
    )
    applied: list[int] = []
    original_call = Modulation.__call__

    def recording_call(self, benchmark, show_tqdm=False):
        applied.append(self.seed)
        return original_call(self, benchmark, show_tqdm)

    monkeypatch.setattr(Modulation, "__call__", recording_call)

    def create(seed: int) -> None:
        cli_benchmarks.create_benchmarks_from_config(
            config_path, tmp_path, ["toy"], ["seeded"], seeds=[seed]
        )

    create(1)
    create(2)
    create(1)

    assert applied == [1, 2]
    for seed in (1, 2):
        assert Benchmark.Load("toy", tmp_path, "seeded", seed=seed)[0].question == f"[{seed}]Q"
    options = _catalog(tmp_path)
    assert options["seeds"] == {"toy": {"plain": [0], "seeded": [1, 2]}}


def test_api_creates_one_variant_per_seed(tmp_path, seeded_registry):
    make_benchmark("Q").save(tmp_path)

    first = create_modulation_variants(
        benchmarks=["toy"], steps=["seeded"], seeds=[2, 1, 2], benchmark_path=tmp_path
    )
    second = create_modulation_variants(
        benchmarks=["toy"], steps=["seeded"], seeds=[1, 3], benchmark_path=tmp_path
    )

    assert first["created"] == ["toy/seeded (seed 2)", "toy/seeded (seed 1)"]
    assert second["created"] == ["toy/seeded (seed 3)"]
    assert second["skipped"] == ["toy/seeded (seed 1)"]
    assert second["seeds"]["toy"]["seeded"] == [1, 2, 3]
    for seed in (1, 2, 3):
        assert Benchmark.Load("toy", tmp_path, "seeded", seed=seed)[0].question == f"[{seed}]Q"
    with pytest.raises(ValueError, match="at least one seed"):
        create_modulation_variants(
            benchmarks=["toy"], steps=["seeded"], seeds=[], benchmark_path=tmp_path
        )


def test_benchmark_command_passes_seed(monkeypatch):
    calls: list[dict] = []
    monkeypatch.setattr(
        main, "create_benchmarks_from_config", lambda **kwargs: calls.append(kwargs)
    )

    main.main(["benchmark", "--benchmarks", "toy", "--seeds", "6", "7"])
    main.main(["benchmark", "--benchmarks", "toy", "--seeds", "4"])
    main.main(["benchmark", "--benchmarks", "toy"])

    assert [call["seeds"] for call in calls] == [[6, 7], [4], [0]]


def test_evaluate_command_accepts_seeds():
    command = ["evaluate", "--models", "m", "--benchmarks", "b", "--modulations", "x"]
    parser = main.build_parser()

    assert parser.parse_args([*command, "--seeds", "1", "2"]).seeds == [1, 2]
    assert parser.parse_args(command).seeds == [0]


# ------------------------------------------------------------------ evaluation


class EchoClient(ModelClient):
    def generate(self, model, messages, **kwargs):
        return ChatResponse(content=messages[-1]["content"])


def _model_config(tmp_path):
    path = tmp_path / "models.toml"
    path.write_text('[providers.local]\ntype = "openai"\n\n[[models]]\nname = "m"\nprovider = "local"\n')
    return path


def _paths(tmp_path) -> EvaluationPaths:
    return EvaluationPaths(
        benchmark_path=tmp_path / "benchmarks.db",
        database_path=tmp_path / "results.db",
        model_config_path=_model_config(tmp_path),
        judge_config_path=tmp_path / "judges.toml",
    )


def _catalog(tmp_path) -> dict:
    return discover_run_options(_paths(tmp_path))


def _store_variants(tmp_path, seeds: tuple[int, ...]) -> None:
    plain = make_benchmark("Q0", "Q1")
    plain.save(tmp_path / "benchmarks.db")
    for seed in seeds:
        tagging_modulation(seed)(plain).save(tmp_path / "benchmarks.db")


def test_run_variants_run_plain_benchmarks_once():
    assert run_variants(["toy"], ["plain", "tagging"], [1, 2]) == [
        ("toy", "plain", 0),
        ("toy", "tagging", 1),
        ("toy", "tagging", 2),
    ]


def test_run_config_requires_stored_seed(tmp_path):
    _store_variants(tmp_path, (1,))
    paths = _paths(tmp_path)

    def config(seeds: list[int]) -> RunConfig:
        return RunConfig(
            provider="local", models=["m"], benchmarks=["toy"], modulations=["tagging"], seeds=seeds
        )

    validate_run_config(config([1]), paths)
    with pytest.raises(ValueError, match="with seed 2 does not exist"):
        validate_run_config(config([1, 2]), paths)
    with pytest.raises(ValueError, match="at least one seed"):
        validate_run_config(config([]), paths)


def test_evaluation_runs_every_seed_and_records_it(tmp_path, monkeypatch):
    _store_variants(tmp_path, (1, 2))
    model = ModelConfig(name="m", provider="local", model="m")
    registry = ModelRegistry(
        providers={"local": ProviderConfig(name="local", type="openai")},
        models={"local": [model]},
    )
    monkeypatch.setattr(runner, "load_model_registry", lambda path: registry)
    monkeypatch.setattr(runner, "load_judge_registry", lambda path: JudgeRegistry(judges={}))
    monkeypatch.setattr(runner, "create_model_client", lambda provider: EchoClient())
    monkeypatch.setattr(runner, "create_request_kwargs", lambda provider, model, **kw: {})

    events: list[dict] = []
    runner.run_evaluation(
        provider_name="local",
        models=[model],
        benchmarks=["toy"],
        modulations=["plain", "tagging"],
        seeds=[1, 2],
        max_size=None,
        benchmark_path=tmp_path / "benchmarks.db",
        database_path=tmp_path / "results.db",
        model_config_path=tmp_path / "models.toml",
        progress_callback=events.append,
    )

    runs = sorted((run["modulation"], run["seed"]) for run in list_runs(tmp_path / "results.db"))
    assert runs == [("plain", 0), ("tagging", 1), ("tagging", 2)]
    started = [event["seed"] for event in events if event["event"] == "combination_started"]
    assert started == [0, 1, 2]

    seed_two = get_results(tmp_path / "results.db", seeds=[2])
    assert [(row["seed"], row["question"]) for row in seed_two] == [(2, "[2]Q0"), (2, "[2]Q1")]


def test_legacy_runs_are_migrated_to_the_default_seed(tmp_path):
    path = tmp_path / "results.db"
    con = sqlite3.connect(path)
    con.execute(
        "CREATE TABLE runs (id INTEGER PRIMARY KEY, model TEXT, benchmark TEXT, "
        "modulation TEXT, system_prompt TEXT, time_start TEXT)"
    )
    con.execute("INSERT INTO runs VALUES (1, 'm', 'toy', 'tagging', 'system', 'now')")
    con.commit()
    con.close()

    connection, cursor = connect_to_result_database(path)
    seeds = cursor.execute("SELECT seed FROM runs").fetchall()
    connection.close()

    assert seeds == [(0,)]


# ------------------------------------------------------------------ chat


def test_chat_pairs_load_the_selected_seed(tmp_path):
    _store_variants(tmp_path, (1, 2))

    plain, modulated = load_pair("toy", "tagging", 2, tmp_path / "benchmarks.db")

    assert plain[0].question == "Q0"
    assert modulated[0].question == "[2]Q0"
