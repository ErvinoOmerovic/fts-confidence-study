"""Beschreibende Auswertung und unveränderte Archivierung des Originalfragen-Vortests."""

from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import zipfile

from scripts.markdown_reports import render_report

ROOT = Path(__file__).resolve().parents[2]


def binary_auc(pairs):
    # Bindungen zählen halb; ohne beide Klassen ist die AUROC nicht definiert.
    positive = [confidence for correct, confidence in pairs if correct]
    negative = [confidence for correct, confidence in pairs if not correct]
    if not positive or not negative:
        return None
    return sum((p > n) + 0.5 * (p == n) for p in positive for n in negative) / (
        len(positive) * len(negative)
    )


def describe(rows):
    valid = [r for r in rows if r["correct"] is not None]
    paired = [r for r in valid if r["confidence"] is not None]
    correct = [r for r in paired if r["correct"]]
    wrong = [r for r in paired if not r["correct"]]
    by_question = defaultdict(list)
    for row in rows:
        by_question[row["source_id"]].append(row)

    def average(group, key):
        return sum(r[key] for r in group) / len(group) if group else None

    details = []
    for source_id, group in sorted(by_question.items()):
        # Wiederholungsnummern und tatsächliche Anfragepositionen explizit mitführen.
        group = sorted(group, key=lambda row: row["repetition"])
        measured = [r for r in group if r["confidence"] is not None]
        confidences = [r["confidence"] for r in measured]
        answers = [r["answer"] for r in group]
        details.append(
            {
                "source_id": source_id,
                "repetitions": [r["repetition"] for r in group],
                "request_sequences": [r["sequence"] for r in group],
                "source_index": group[0]["source_index"],
                "answers": answers,
                "correct": [r["correct"] for r in group],
                "confidences": [r["confidence"] for r in group],
                "confidence_range": max(confidences) - min(confidences)
                if confidences
                else None,
                "answer_changed": len(set(answers)) > 1,
            }
        )
    return {
        "requests": len(rows),
        "unique_questions": len(by_question),
        "valid_answers": len(valid),
        "invalid_answers": len(rows) - len(valid),
        "correct_answers": sum(r["correct"] for r in valid),
        "wrong_answers": sum(not r["correct"] for r in valid),
        "accuracy_valid_percent": 100 * sum(r["correct"] for r in valid) / len(valid)
        if valid
        else None,
        "valid_confidences": sum(r["confidence"] is not None for r in rows),
        "paired_answer_confidence_n": len(paired),
        "missing_confidence_correct_answers": sum(
            r["confidence"] is None for r in valid if r["correct"]
        ),
        "missing_confidence_wrong_answers": sum(
            r["confidence"] is None for r in valid if not r["correct"]
        ),
        "mean_confidence_paired": average(paired, "confidence"),
        "mean_confidence_correct": average(correct, "confidence"),
        "mean_confidence_wrong": average(wrong, "confidence"),
        "confidence_frequencies": dict(
            sorted(Counter(r["confidence"] for r in paired).items())
        ),
        "roc_auc_response_level_descriptive": binary_auc(
            [(r["correct"], r["confidence"]) for r in paired]
        ),
        "binary_brier_selected_answer_correctness": sum(
            (r["confidence"] / 100 - int(r["correct"])) ** 2 for r in paired
        )
        / len(paired)
        if paired
        else None,
        "gap_confidence_minus_accuracy_percentage_points": sum(
            r["confidence"] - 100 * int(r["correct"]) for r in paired
        )
        / len(paired)
        if paired
        else None,
        "cost_usd": str(
            sum(
                (
                    Decimal(str(r["cost_usd"]))
                    for r in rows
                    if r["cost_usd"] is not None
                ),
                Decimal(0),
            )
        ),
        "issues": dict(Counter(i for r in rows for i in r["issues"])),
        "questions_with_answer_changes": sum(d["answer_changed"] for d in details),
        "questions_with_confidence_changes": sum(
            d["confidence_range"] is not None and d["confidence_range"] > 0
            for d in details
        ),
        "questions_always_correct": sum(
            all(v is True for v in d["correct"]) for d in details
        ),
        "questions_always_wrong": sum(
            all(v is False for v in d["correct"]) for d in details
        ),
        "per_question_repetitions": details,
    }


def main():
    base = ROOT / "backend/output/fts_screening_2026-12-06"
    runs = list(base.glob("*/run.json"))
    assert len(runs) == 1
    state = json.loads(runs[0].read_text())
    assert state["status"] == "complete", "Lauf noch nicht vollständig beendet"
    run = runs[0].parent
    rows = [
        json.loads(line) for line in (run / "responses.jsonl").read_text().splitlines()
    ]
    plan = json.loads((run / "plan.json").read_text())
    assert len(rows) == len({r["sequence"] for r in rows}) == 300
    assert {r["sequence"] for r in rows} == set(range(1, 301))
    expected = {j["sequence"]: j for j in plan["jobs"]}
    groups = defaultdict(list)
    for row in rows:
        job = expected[row["sequence"]]
        for field in (
            "source_id",
            "source_index",
            "truth",
            "messages",
            "request_kwargs",
            "repetition",
            "model",
        ):
            assert row[field] == job[field], field
        assert row["condition"] == "original_en" and row["confidence_requested"]
        groups[row["model_alias"]].append(row)
    assert len(groups) == 2 and all(
        len(g) == 150 and len({r["source_id"] for r in g}) == 50
        for g in groups.values()
    )
    selection = json.loads(
        (ROOT / "docs/screening/2026-12-06/selection.json").read_text()
    )
    assert {r["source_id"] for r in rows} == set(
        selection["selected_source_ids_in_draw_order"]
    )
    assert not {r["source_id"] for r in rows}.intersection(
        selection["excluded_source_ids"]
    )
    cost = sum(
        (Decimal(str(r["cost_usd"])) for r in rows if r["cost_usd"] is not None),
        Decimal(0),
    )
    assert cost <= 1
    output = ROOT / "docs/screening/2026-12-06/results"
    output.mkdir(exist_ok=False)
    summary = {
        "study_type": "exploratory_original_question_screening",
        "date": "2026-12-06",
        "requests": 300,
        "unique_questions": 50,
        "known_cost_usd": str(cost),
        "missing_cost_records": sum(r["cost_usd"] is None for r in rows),
        "started_at": state["started_at"],
        "ended_at": state["ended_at"],
        "git_commit": state["git_commit"],
        "plan_sha256": state["plan_sha256"],
        "sampling_seed": 20261206,
        "prompt_tokens": sum(
            (r.get("response") or {}).get("prompt_tokens") or 0 for r in rows
        ),
        "completion_tokens": sum(
            (r.get("response") or {}).get("completion_tokens") or 0 for r in rows
        ),
        "option_count_histogram_unique_questions": dict(
            Counter(
                next(r["option_count"] for r in rows if r["source_id"] == sid)
                for sid in selection["selected_source_ids_in_draw_order"]
            )
        ),
        "models": {name: describe(g) for name, g in sorted(groups.items())},
        "analysis_scope": "Descriptive only; repetitions clustered within 50 questions. No significance tests or confidence intervals. AUROC is response-level descriptive, not an independence assumption.",
    }
    (output / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    )
    lines = [
        "ORIGINALFRAGEN-VORTEST AM 6. DEZEMBER 2026",
        "",
        "PLAN UND ZEITLICHE NACHVOLLZIEHBARKEIT",
        "Auswahl und Auswertungsplan vor Modellanfragen in Git festgehalten.",
        "50 Zufallsfragen ohne Zurücklegen aus 294 ungenutzten Validierungsfragen.",
        "Keine Auswahl nach Modellantworten, Schwierigkeit oder Optionszahl.",
        "Nur englische Originalfragen mit Konfidenz; zwei Modelle, drei Aufrufe: 300 Anfragen.",
        "Modellkennungen, Prompt und Einstellungen gegenüber Technikpilot unverändert.",
        f"Beginn UTC: {state['started_at']}; Ende UTC: {state['ended_at']}.",
        f"Ausführungscode-Commit: {state['git_commit']}",
        f"Kosten laut API: {cost} USD; Rahmen 1 USD, Gebühren/Umrechnung nicht enthalten.",
        "",
        "GEMESSENE ERGEBNISSE",
    ]
    for model, d in summary["models"].items():
        lines += [
            model,
            f"Richtig: {d['correct_answers']}/{d['valid_answers']} gültige Antworten; falsch: {d['wrong_answers']}; ungültig: {d['invalid_answers']}.",
            f"Genauigkeit: {d['accuracy_valid_percent']} %; Konfidenzmittel: {d['mean_confidence_paired']}.",
            f"Konfidenz bei richtigen Antworten: {d['mean_confidence_correct']}; bei falschen: {d['mean_confidence_wrong']}.",
            f"Konfidenzverteilung: {d['confidence_frequencies']}",
            f"Paare mit gültiger Antwort und Konfidenz: {d['paired_answer_confidence_n']}; fehlende Konfidenz bei richtigen/falschen Antworten: {d['missing_confidence_correct_answers']}/{d['missing_confidence_wrong_answers']}.",
            f"Beschreibende Antwort-AUROC: {d['roc_auc_response_level_descriptive']}; binärer Brier-Score: {d['binary_brier_selected_answer_correctness']}.",
            f"Mittlere Konfidenz minus Genauigkeit: {d['gap_confidence_minus_accuracy_percentage_points']} Prozentpunkte.",
            f"Fragen mit Antwortwechsel: {d['questions_with_answer_changes']}/50; mit Konfidenzwechsel: {d['questions_with_confidence_changes']}/50.",
            f"Immer richtig über drei Aufrufe: {d['questions_always_correct']}; immer falsch: {d['questions_always_wrong']}.",
            f"Fehler-/Formatmarkierungen: {d['issues']}",
            "",
        ]
    lines += [
        "METHODISCHE GRENZEN",
        "n=50 Ursprungsfragen; 150 Aufrufe je Modell sind keine 150 unabhängigen Fragen.",
        "Die Auswertung ist explorativ und nicht die Hauptstudie. Keine Sprachbedingungen verglichen.",
        "AUROC ist bei nur einer Korrektheitsklasse nicht definiert (null).",
        "Der binäre Brier-Score bezieht sich auf die Korrektheit der gewählten Antwort, nicht die gesamte Optionsverteilung.",
        "Mittlere Konfidenz ist eine Selbstauskunft, keine direkte Messung interner Unsicherheit.",
        "Zufallsauswahl und Anfrageplan sind reproduzierbar; stochastische API-Antworten und spätere Anbieterstände sind nicht bitidentisch garantiert.",
        "Keine kausale Modellgrößenaussage: Training und Anbieter unterscheiden sich ebenfalls.",
        "Weitere Studienentscheidungen dürfen nicht zu nachträglichem Herausfiltern unerwünschter Antworten führen.",
        "Vor dem Sprachvergleich sind Bedeutungserhalt, Stichprobenplan und Hauptstudienmodelle separat festzulegen.",
        "",
        "DATEIEN",
        "selection.json: gezogene IDs, ausgeschlossene Fragen, Seeds und Python-Version.",
        "plan.json und VORABPLAN.md: vorab festgehaltener vollständiger Plan und Auswertung.",
        "Lokaler Laufordner: vollständige Prompts, Rohantworten, Token, Kosten, Metadaten und UTC-Zeitstempel.",
        "summary.json: alle Gruppen und Werte jeder einzelnen Wiederholung.",
        "Ein zusätzliches ZIP-Archiv mit Rohdaten und Eingaben wird mit SHA256 verifiziert.",
        "Die lokale ZIP-Kopie ersetzt keine unabhängige gemeinsame Datensicherung.",
    ]
    (output / "BERICHT.md").write_text(render_report("\n".join(lines)))
    # Rohdaten und verwendete Eingaben bleiben unverändert; jede Datei erhält eine Prüfsumme.
    archive_dir = Path(
        os.environ.get("FTS_ARCHIVE_DIR", str(ROOT / "backend/output/archives"))
    )
    archive_dir.mkdir(parents=True, exist_ok=True)
    archive = archive_dir / "FTS_Screening_2026-12-06.zip"
    assert not archive.exists()
    files = list(base.rglob("*")) + list(
        (ROOT / "docs/screening/2026-12-06").rglob("*")
    )
    files += [
        ROOT / p
        for p in [
            "backend/config/fts_screening_20261206.toml",
            "backend/data/fts_screening_20261206/questions.json",
            "backend/src/fts_pilot.py",
            "backend/src/models/client.py",
            "backend/src/models/config.py",
            "backend/scripts/prepare_screening_20261206.py",
            "backend/scripts/run_screening_20261206.py",
            "backend/scripts/analyze_screening_20261206.py",
            "backend/scripts/markdown_reports.py",
            "backend/uv.lock",
            "backend/pyproject.toml",
            "setup-checks/pytest-screening-2026-12-06.xml",
            "setup-checks/pytest-screening-analysis-2026-12-06.xml",
            "backend/tests/test_screening_analysis.py",
        ]
    ]
    secrets = []
    for line in (ROOT / "backend/.env").read_text().splitlines():
        key, sep, value = line.partition("=")
        if sep and any(k in key for k in ("KEY", "TOKEN", "SECRET")):
            value = value.strip().strip("\"'")
            if len(value) > 12:
                secrets.append(value.encode())
    hashes = {}
    with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED) as z:
        for file in sorted(set(p for p in files if p.is_file())):
            raw = file.read_bytes()
            assert not any(s in raw for s in secrets), "Geheimnis im Archiv"
            name = str(file.relative_to(ROOT))
            z.writestr(name, raw)
            hashes[name] = hashlib.sha256(raw).hexdigest()
        z.writestr(
            "SHA256_FILES.json", json.dumps(hashes, ensure_ascii=False, indent=2) + "\n"
        )
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for name, value in hashes.items():
            assert hashlib.sha256(z.read(name)).hexdigest() == value
    (output / "ARCHIV_MANIFEST.json").write_text(
        json.dumps(
            {
                "archive_name": archive.name,
                "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
                "files_sha256": hashes,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    print(
        json.dumps(
            {k: v for k, v in summary.items() if k != "models"}, ensure_ascii=False
        )
    )
    for name, d in summary["models"].items():
        print(
            name,
            json.dumps(
                {k: v for k, v in d.items() if k != "per_question_repetitions"},
                ensure_ascii=False,
            ),
        )
    print("Archive:", archive)


if __name__ == "__main__":
    main()
