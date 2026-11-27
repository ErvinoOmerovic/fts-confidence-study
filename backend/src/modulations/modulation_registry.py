from ..benchmarks.names import DEFAULT_SEED
from .modulation import Modulation, SampleFn, TextFn, compose_sample_fns
from . import modulation_functions

import re
from functools import partial, reduce
from pathlib import Path
from typing import Any, Callable
import tomllib

import tomli_w


CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "modulations.toml"
CUSTOM_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "custom_modulations.toml"
NAME_PATTERN = re.compile(r"^[A-Za-z0-9-]+$")
CUSTOM_CATEGORY = "custom"
SYSTEM_TEXT_FUNCTION = "append"
SYSTEM_TEXT_SEPARATOR = "\n\n"


MODULATIONS: dict[str, Modulation] = {}
"""All modulations built with ``DEFAULT_SEED``; use ``load_modulations`` for other seeds."""


def _configured_steps(config: list[dict], seed: int) -> list[Callable]:
    """Resolve configured steps to modulation functions with their arguments and seed prefilled."""
    steps: list[Callable] = []

    for c in config:
        try:
            name = c["name"]
            args = c["args"]
        except KeyError as e:
            e.add_note("Error stems from the modulations configuration file.")
            raise e

        if name not in modulation_functions.__all__:
            raise ValueError(f"Unknown modulation function {name}")
        if "seed" in args:
            raise ValueError(
                f"Modulation function {name} must not configure a seed; "
                "the seed is chosen when the modulations are loaded."
            )

        steps.append(partial(getattr(modulation_functions, name), **args, seed=seed))

    return steps


def _convert_config_to_text_fn(config: list[dict], seed: int) -> TextFn:
    """Chain text steps ``fn(text, **args, seed) -> str``."""
    return reduce(
        lambda chained, step: lambda text: step(chained(text)),
        _configured_steps(config, seed),
        lambda text: text,
    )


def _convert_config_to_sample_fn(config: list[dict], seed: int) -> SampleFn:
    """Chain sample steps ``fn(sample, index, **args, seed) -> Sample``."""
    return reduce(
        compose_sample_fns,
        _configured_steps(config, seed),
        lambda sample, index: sample,
    )


def _convert_config_to_mod(
    config: dict, seed: int, taken: dict[str, Modulation]
) -> Modulation:
    try:
        name = _validate_name_format(config["name"])
    except KeyError as e:
        e.add_note("Error stems from the modulations configuration file.")
        raise e
    if name in taken:
        raise ValueError(f"The modulation name '{name}' is already taken.")

    def text_fn(section: str) -> TextFn | None:
        return _convert_config_to_text_fn(config[section], seed) if section in config else None

    return Modulation(
        name=name,
        question_fn=text_fn("question"),
        answer_fn=text_fn("answer"),
        system_fn=text_fn("system"),
        category=str(config.get("category", "other")),
        options_fn=text_fn("options"),
        sample_fn=(
            _convert_config_to_sample_fn(config["sample"], seed) if "sample" in config else None
        ),
        seed=seed,
    )


def _validate_name_format(name: str) -> str:
    normalized = name.strip()
    if not normalized:
        raise ValueError("Modulation name is required.")
    if normalized == "plain":
        raise ValueError("'plain' is reserved for unmodified benchmarks.")
    if "_" in normalized:
        raise ValueError("Use hyphens instead of underscores in modulation names.")
    if not NAME_PATTERN.match(normalized):
        raise ValueError("Use only letters, numbers, and hyphens in modulation names.")
    return normalized


def _validate_custom_name(name: str) -> str:
    normalized = _validate_name_format(name)
    if normalized in MODULATIONS:
        raise ValueError(f"The modulation name '{normalized}' is already taken.")
    return normalized


def _read_definitions(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("rb") as f:
        content = tomllib.load(f)

    return content.get("modulation", [])


def _write_definitions(path: Path, definitions: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f:
        tomli_w.dump({"modulation": definitions}, f)


def _system_text(definition: dict[str, Any]) -> str | None:
    """Returns the appended system text if `definition` is a pure system-text modulation."""
    if any(key in definition for key in ("question", "options", "answer", "sample")):
        return None
    steps = definition.get("system", [])
    if len(steps) != 1 or steps[0].get("name") != SYSTEM_TEXT_FUNCTION:
        return None
    to_append = str(steps[0].get("args", {}).get("to_append", ""))
    if not to_append.startswith(SYSTEM_TEXT_SEPARATOR):
        return None
    return to_append.removeprefix(SYSTEM_TEXT_SEPARATOR)


def load_modulations(seed: int) -> dict[str, Modulation]:
    """Build all predefined and custom modulations with the given seed."""
    modulations = {"plain": Modulation.PLAIN(seed)}

    # read predefined modulation config, then custom modulation config
    for mod_config in _read_definitions(CONFIG_PATH) + _read_definitions(CUSTOM_CONFIG_PATH):
        modulation = _convert_config_to_mod(mod_config, seed, modulations)
        modulations[modulation.name] = modulation

    return modulations


def reload_custom_modulations() -> None:
    modulations = load_modulations(DEFAULT_SEED)
    MODULATIONS.clear()
    MODULATIONS.update(modulations)


def create_text_modulation_definition(
    *,
    name: str,
    system_text: str,
    overwrite: bool = False,
) -> dict[str, str | bool | None]:
    normalized_name = _validate_name_format(name)
    normalized_text = system_text.strip()
    if not normalized_text:
        raise ValueError("System prompt text is required.")

    definitions = _read_definitions(CUSTOM_CONFIG_PATH)
    existing_index = next(
        (
            index
            for index, item in enumerate(definitions)
            if item.get("name") == normalized_name
        ),
        None,
    )
    if existing_index is None:
        _validate_custom_name(normalized_name)
    elif not overwrite:
        raise ValueError(f"Modulation '{normalized_name}' already exists.")

    definition: dict[str, Any] = {
        "name": normalized_name,
        "category": CUSTOM_CATEGORY,
        "system": [
            {
                "name": SYSTEM_TEXT_FUNCTION,
                "args": {"to_append": f"{SYSTEM_TEXT_SEPARATOR}{normalized_text}"},
            },
        ],
    }
    if existing_index is None:
        definitions.append(definition)
    else:
        definitions[existing_index] = definition

    _write_definitions(CUSTOM_CONFIG_PATH, definitions)
    reload_custom_modulations()
    return _definition_details(normalized_name, definition)


def _definition_details(
    name: str, custom_definition: dict[str, Any] | None
) -> dict[str, str | bool | None]:
    system_text = _system_text(custom_definition) if custom_definition else None
    return {
        "name": name,
        "type": "code" if system_text is None else "system_text",
        "system_text": system_text,
        "custom": custom_definition is not None,
        "category": MODULATIONS[name].category,
    }


def modulation_definition_details() -> list[dict[str, str | bool | None]]:
    custom_by_name = {
        str(definition.get("name")): definition
        for definition in _read_definitions(CUSTOM_CONFIG_PATH)
    }
    return [
        _definition_details(name, custom_by_name.get(name))
        for name in sorted(MODULATIONS)
    ]


reload_custom_modulations()

__all__ = [
    "MODULATIONS",
    "load_modulations",
    "create_text_modulation_definition",
    "modulation_definition_details",
    "reload_custom_modulations",
]
