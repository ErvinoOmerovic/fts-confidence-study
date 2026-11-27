import tomllib
from math import prod
from pathlib import Path
from typing import Sequence

from datasets import load_dataset

from src import Benchmark, convert_dataset
from src.evaluation.answers import AnswerExtraction
from src.benchmarks.names import DEFAULT_SEED
from src.modulations import Modulation, load_modulations


def create_benchmark(name: str, properties: dict, size: int | None = None):
    """
    Creates a benchmark based on the given properties.

    `size` caps the number of samples and takes precedence over the `size` property.
    """
    # extract properties
    try:
        ds_hf = properties["ds_hf"].copy()
        ds_split = ds_hf.pop("split", None)

        system_prompt = properties["system_prompt"]
        comparison_type = properties.get("comparison_type", "equals")
        llm_judge = properties.get("llm_judge")
        answer_extraction = properties.get("answer_extraction", "none")

        if size is None:
            size = properties.get("size", None)

        question_field = properties.get("question_field", "question")
        answer_field = properties.get("answer_field", "answer")

        options_field = properties.get("options_field", None)
        options_labels_field = properties.get("options_labels_field", None)
        answer_index_base = properties.get("answer_index_base", None)
        mc_system_addendum = properties.get("mc_system_addendum", None)

        question_regex = properties.get("question_regex", None)
        answer_regex = properties.get("answer_regex", None)
    except KeyError as e:
        raise KeyError(f"Missing key '{e.args[0]}' for benchmark '{name}'")

    # load dataset
    ds_raw = load_dataset(**ds_hf)

    if ds_split is not None:
        ds_raw = ds_raw[ds_split]

    # convert dataset to nice question/answer format
    try:
        ds_converted = convert_dataset(
            dataset=ds_raw,
            question_field=question_field,
            answer_field=answer_field,
            options_field=options_field,
            options_labels_field=options_labels_field,
            answer_index_base=answer_index_base,
            question_regex=question_regex,
            answer_regex=answer_regex,
        )
    except Exception as e:
        e.add_note(f"Occured for benchmark '{name}'")
        raise e

    # if dataset is multiple-choice, append info to system_prompt
    if options_field is not None:
        if mc_system_addendum is None:
            mc_system_addendum = "The question is multiple-choice. The options are numbered starting at 1. Answer in the format [[x]], where x is the option number you want to choose."

        system_prompt += "\n" + mc_system_addendum

    # create and save benchmark
    out = Benchmark(
        name=name,
        dataset=ds_converted,
        system_prompt=system_prompt,
        comparison_type=comparison_type,  # type: ignore
        llm_judge=llm_judge,
        answer_extraction=answer_extraction,  # type: ignore
    )[:size]

    return out


def parse_modulations(modulations: list[str], seed: int = DEFAULT_SEED) -> list[Modulation]:
    """
    Converts modulation names to modulations built with the given seed.

    A modulation name can be e.g. "mod1_mod2", which indicates the composition of mod2 and mod1 (mod1 is applied first)
    """
    available = load_modulations(seed)
    modulations_converted: list[Modulation] = []

    for mod_name in modulations:
        mod_list: list[Modulation] = []

        # check validity of modulation names and convert to modulations
        for submod_name in reversed(mod_name.split("_")):
            if submod_name not in available:
                raise ValueError(f"Unknown modulation {submod_name}")

            mod_list.append(available[submod_name])

        # compose sub-modulations and add to list
        modulations_converted.append(prod(mod_list))  # type: ignore

    return modulations_converted


def select_benchmark_configs(config: dict, benchmarks: list[str]) -> list[dict]:
    """
    Selects the named benchmark definitions from a parsed benchmark config in the given order.

    Benchmarks with the 'ignore' flag cannot be selected.
    """
    if not benchmarks:
        raise ValueError("Select at least one benchmark.")

    definitions: dict[str, dict] = {}
    ignored: set[str] = set()
    for properties in config.get("benchmark", []):
        try:
            name = properties["name"]
        except KeyError:
            raise KeyError(f"There is a benchmark without a name: {properties}")

        if properties.get("ignore", False):
            ignored.add(name)
        else:
            definitions[name] = properties

    selected_ignored = [name for name in benchmarks if name in ignored]
    if selected_ignored:
        raise ValueError(
            f"Benchmark(s) marked as 'ignore' cannot be selected: {', '.join(selected_ignored)}"
        )

    unknown = [name for name in benchmarks if name not in definitions]
    if unknown:
        raise ValueError(
            f"Unknown benchmark(s): {', '.join(unknown)}. "
            f"Available: {', '.join(definitions)}"
        )

    return [definitions[name] for name in dict.fromkeys(benchmarks)]


def _stored_size(
    name: str,
    path: str | Path,
    modulation: str = "",
    answer_extraction: AnswerExtraction | None = None,
    seed: int = DEFAULT_SEED,
) -> int | None:
    """Returns the number of samples of a stored benchmark variant or None if there is none."""
    if not Benchmark.IsBenchmark(
        name, path, modulation, answer_extraction=answer_extraction, seed=seed
    ):
        return None

    return len(
        Benchmark.Load(
            name,
            path,
            modulation,
            answer_extraction=answer_extraction,
            seed=seed,
            prefer_latest=True,
        )
    )


def create_benchmarks_from_config(
    config_path: str | Path,
    benchmarks_path: str | Path,
    benchmarks: list[str],
    modulations: list[str] | None = None,
    max_size: int | None = None,
    skip_existing: bool = True,
    seeds: Sequence[int] = (DEFAULT_SEED,),
):
    """
    Creates the plain and modulated variants of benchmarks defined in a config file.

    `benchmarks` selects benchmarks by name; benchmarks with the 'ignore' flag cannot be selected.
    `max_size` caps the number of samples and takes precedence over the configured `size`.
    With `skip_existing`, stored variants are reused unless they hold fewer samples than requested.
    `seeds` is used by all modulations and identifies the modulated variants; plain benchmarks
    don't depend on it.
    """
    if max_size is not None and max_size < 1:
        raise ValueError(f"Maximum number of samples must be positive, but got {max_size}")

    modulations_by_seed = {
        seed: parse_modulations(modulations or [], seed)
        for seed in dict.fromkeys(seeds)
    }

    with Path(config_path).open("rb") as f:
        config = tomllib.load(f)

    for properties in select_benchmark_configs(config, benchmarks):
        bm_name = properties["name"]
        size = max_size if max_size is not None else properties.get("size")

        # default answer extraction is "whole"
        answer_extraction = properties.setdefault("answer_extraction", "whole")

        # get plain benchmark
        stored_size = _stored_size(
            bm_name, benchmarks_path, answer_extraction=answer_extraction
        )
        if skip_existing and stored_size is not None and (size is None or stored_size >= size):
            # benchmark exists with enough samples and skip_existing is true -> load it
            bm = Benchmark.Load(
                bm_name,
                benchmarks_path,
                answer_extraction=answer_extraction,
                prefer_latest=True,
            )[:size]
        else:
            # benchmark doesn't exist or has too few samples -> create and save it
            bm = create_benchmark(bm_name, properties, size=size)
            bm.save(benchmarks_path)

        # apply modulations
        for seed, modulations_converted in modulations_by_seed.items():
            for mod in modulations_converted:
                # skip modulated benchmark if it already covers all samples (but only if skip_existing is true)
                if skip_existing:
                    stored_size = _stored_size(
                        bm_name, benchmarks_path, mod.name, answer_extraction, seed
                    )
                    if stored_size is not None and stored_size >= len(bm):
                        continue

                # apply modulation
                bm_new = mod(bm, show_tqdm=True)
                bm_new.save(benchmarks_path)
