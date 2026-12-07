"""Vorab festgelegte Zufallsauswahl ohne Berücksichtigung von Modellantworten."""

import hashlib
import json
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.markdown_reports import render_report
from src import Benchmark
from src.fts_pilot import build_plan, utc_now


def main():
    backend = Path(__file__).resolve().parents[1]
    root = backend.parent
    target = root / "docs/screening/2026-12-06"
    target.mkdir(parents=True, exist_ok=False)
    manifest = json.loads(
        (root / "setup-checks/arc-import-2026-11-27.json").read_text()
    )
    ids = manifest["splits"]["validation"]["source_ids_in_prism_sample_order"]
    previous = json.loads((backend / "data/fts_pilot/questions.json").read_text())
    excluded = {item["source_id"] for item in previous["items"]}
    benchmark = Benchmark.Load("arc_challenge_pilot", backend / "output/benchmarks.db")
    # Kanonische Sortierung nach Quell-ID macht die Auswahl unabhängig von SQL-Abfrageplänen.
    eligible = sorted(
        (source_id, index)
        for index, source_id in enumerate(ids)
        if source_id not in excluded
    )
    assert len(eligible) == 294 and len(excluded) == 5
    chosen = random.Random(20261206).sample(eligible, 50)
    items = []
    for source_id, index in chosen:
        sample = benchmark[index]
        items.append(
            {
                "source_id": source_id,
                "source_index": index,
                "answer": int(sample.answer),
                "original_question": sample.question,
                "original_options": list(sample.options),
                "variants": {
                    "original_en": {
                        "question": sample.question,
                        "options": list(sample.options),
                    }
                },
                "human_review_status": "approved",
                "review_method": "unmodified_source_with_user_authorized_execution",
            }
        )
    data = {
        "schema_version": 1,
        "dataset": "allenai/ai2_arc",
        "subset": "ARC-Challenge",
        "revision": manifest["revision"],
        "split": "validation",
        "benchmark": "arc_challenge_pilot",
        "selection": "50 without replacement from 294 unused validation items, source IDs sorted lexicographically, Python random.Random(20261206).sample. No difficulty/answer/option-count filter.",
        "items": items,
    }
    data_path = backend / "data/fts_screening_20261206/questions.json"
    data_path.parent.mkdir(exist_ok=False)
    data_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    config_path = backend / "config/fts_screening_20261206.toml"
    config = (backend / "config/fts_pilot.toml").read_text()
    config = config.replace("order_seed = 20261127", "order_seed = 20261206")
    config = (
        """# Originalfragen-Screening am 06.12.2026; 300 Anfragen, höchstens 1 USD.
# Modelle, Prompt und Generierungseinstellungen gegenüber dem ersten Pilot unverändert.
conditions = ["original_en"]
include_original_controls = false
"""
        + "\n".join(line for line in config.splitlines() if not line.startswith("#"))
        + "\n"
    )
    assert not config_path.exists()
    config_path.write_text(config)
    plan = build_plan(data_path, config_path)
    assert len(plan["jobs"]) == 300
    (target / "plan.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2) + "\n"
    )
    selection = {
        "created_at_utc": utc_now(),
        "sampling_seed": 20261206,
        "order_seed": 20261206,
        "population_n": 299,
        "eligible_n": 294,
        "selected_n": 50,
        "excluded_source_ids": sorted(excluded),
        "eligible_pool_sha256": hashlib.sha256(
            json.dumps(eligible).encode()
        ).hexdigest(),
        "selected_source_ids_in_draw_order": [x[0] for x in chosen],
        "source_indices_in_draw_order": [x[1] for x in chosen],
        "python_version": sys.version,
        "plan_sha256": plan["plan_sha256"],
        "planning_reserve_usd": plan["cost_reserve_usd"],
    }
    (target / "selection.json").write_text(
        json.dumps(selection, ensure_ascii=False, indent=2) + "\n"
    )
    (target / "VORABPLAN.md").write_text(render_report("""EXPLORATIVER VORTEST AM 6. DEZEMBER 2026
Vor dem ersten Modellaufruf dokumentiert, keine formale externe Präregistrierung.
50 unbenutzte ARC-Challenge-Validierungsfragen, gleichwahrscheinliche Ziehung
ohne Zurücklegen aus 294 Fragen. Die fünf Fragen des Technikpiloten ausgeschlossen.
Kein Schwierigkeitsfilter, keine Auswahl nach richtigen/falschen Antworten.
Keine Filterung auf eine bestimmte Optionszahl. IDs, Seed und Eingaben gespeichert.
Zwei bisherige Qwen-Instruct-Modelle, je drei unabhängige Aufrufe: 300 Anfragen.
Nur englische Originalfragen mit numerischer Konfidenz, keine anderen Bedingungen.
Gleiche Prompts, Temperatur 0,7, top_p 1,0 und maximal 128 Ausgabetokens.
Feste Anbieter, keine automatischen Wiederholungen und keine Reparaturabfragen.
Budget 1 USD, rechnerische Reserve 0,2784 USD. Bei API-/Kostenproblemen Abbruch.
Auswertung: gültige/ungültige Antworten getrennt, Genauigkeit pro Modell,
Konfidenzverteilung, Konfidenz bei richtigen/falschen Antworten und Wiederholungsstreuung.
AUROC nur bei vorhandenen richtigen und falschen gültigen Antworten; binärer
Brier-Score bezieht sich auf die Korrektheit der gewählten Antwort, nicht alle Optionen.
Keine Signifikanztests, keine Spracheffektanalyse. Wiederholungen sind verschachtelt,
n=50 Ursprungsfragen; 150 Aufrufe je Modell sind keine 150 unabhängigen Fragen.
Keine nachträgliche Auswahl nur falsch beantworteter Fragen für die Hauptstudie.
Weitere Studienentscheidungen werden nach der Auswertung separat dokumentiert.
"""))
    print(
        json.dumps(
            {
                "questions": 50,
                "requests": 300,
                "reserve_usd": plan["cost_reserve_usd"],
                "selection_sha256": hashlib.sha256(
                    (target / "selection.json").read_bytes()
                ).hexdigest(),
            }
        )
    )


if __name__ == "__main__":
    main()
