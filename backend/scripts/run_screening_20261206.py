"""Beauftragter Originalfragen-Vortest mit unveränderten Anbietergrenzen."""

from pathlib import Path
import sys
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.fts_pilot import BACKEND, build_plan, execute_plan


def main():
    config = BACKEND / "config/fts_screening_20261206.toml"
    plan = build_plan(BACKEND / "data/fts_screening_20261206/questions.json", config)
    assert len(plan["jobs"]) == 300 and all(
        j["confidence_requested"] and j["condition"] == "original_en"
        for j in plan["jobs"]
    )
    output = BACKEND / "output/fts_screening_2026-12-06"
    # Der separate Ordner verhindert versehentliche Wiederholung und Überschreiben.
    output.mkdir(exist_ok=False)
    load_dotenv(BACKEND / ".env")
    print(execute_plan(plan, config, output), flush=True)


if __name__ == "__main__":
    main()
