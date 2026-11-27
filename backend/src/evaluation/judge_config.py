from dataclasses import dataclass
from pathlib import Path
import tomllib


@dataclass(frozen=True)
class JudgeDefinition:
    name: str
    provider: str
    model: str
    system_prompt: str


@dataclass(frozen=True)
class JudgeRegistry:
    judges: dict[str, JudgeDefinition]

    def resolve(self, name: str) -> JudgeDefinition:
        try:
            return self.judges[name]
        except KeyError:
            available = ", ".join(sorted(self.judges))
            suffix = f" Available judges: {available}" if available else ""
            raise ValueError(f"Unknown LLM judge '{name}'.{suffix}") from None


def load_judge_registry(path: str | Path) -> JudgeRegistry:
    path = Path(path)
    if not path.exists():
        return JudgeRegistry(judges={})

    with path.open("rb") as f:
        raw = tomllib.load(f)

    judges: dict[str, JudgeDefinition] = {}
    for entry in raw.get("judge", []):
        definition = JudgeDefinition(
            name=entry["name"],
            provider=entry["provider"],
            model=entry["model"],
            system_prompt=entry["system_prompt"],
        )
        if definition.name in judges:
            raise ValueError(f"Duplicate LLM judge '{definition.name}' in '{path}'.")
        judges[definition.name] = definition

    return JudgeRegistry(judges=judges)


def judge_config_path_from_model_config(model_config_path: str | Path) -> Path:
    return Path(model_config_path).expanduser().resolve().with_name("judges.toml")
