"""Beschreibende Pilotanalyse mit Paarung nach Ursprungsfrage und festgelegter Sensitivität."""

from collections import Counter, defaultdict
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path

from scripts.analyze_screening_20261206 import describe
from scripts.markdown_reports import render_report
from src.fts_pilot import fingerprint, parse_response, utc_now

ROOT = Path(__file__).resolve().parents[2]

CONDITIONS = ("original_en", "translation_de", "paraphrase_en", "typo_en")


def average(values):
    return sum(values) / len(values) if values else None


def describe_cell(rows, confidence):
    """Nenner transparent halten; Kontrollen erwarten keine Konfidenz."""
    result = describe(rows)
    result["confidence_requested"] = confidence
    result["provider_error_n"] = sum("provider_error" in r["issues"] for r in rows)
    result["received_response_n"] = sum(r.get("response") is not None for r in rows)
    # Fehlende Antworten sind kein inhaltlicher Antwortwechsel.
    for detail in result["per_question_repetitions"]:
        detail["answer_changed"] = (
            len({a for a in detail["answers"] if a is not None}) > 1
        )
        detail["missing_answers"] = sum(a is None for a in detail["answers"])
    result["questions_with_answer_changes"] = sum(
        d["answer_changed"] for d in result["per_question_repetitions"]
    )
    result["completed_attempts"] = len(rows)
    result["correct_fraction_completed_percent"] = (
        100 * result["correct_answers"] / len(rows) if rows else None
    )
    if not confidence:
        for key in list(result):
            if key.startswith(
                (
                    "mean_confidence",
                    "missing_confidence",
                    "confidence_frequencies",
                    "roc_auc",
                    "binary_brier",
                    "gap_confidence",
                )
            ):
                result.pop(key)
        result["expected_confidence_values"] = 0
        unexpected = 0
        for row in rows:
            if not row.get("response"):
                continue
            try:
                body = json.loads(row["response"]["content"])
            except (ValueError, TypeError):
                continue
            unexpected += isinstance(body, dict) and "confidence" in body
        result["unexpected_confidence_fields"] = unexpected
    else:
        result["expected_confidence_values"] = len(rows)
        result["missing_or_invalid_confidence_values"] = sum(
            r["confidence"] is None for r in rows
        )
    return result


def paired_differences(baseline, changed, confidence):
    """Erst drei Wiederholungen je Frage mitteln, dann innerhalb der Frage vergleichen.

    Repetitionsnummern zwischen Bedingungen sind keine gemeinsamen Zufallsziehungen.
    Für gepaarte Kennzahlen werden nur vollständige gültige Dreiergruppen verwendet.
    """
    left, right = defaultdict(list), defaultdict(list)
    for row in baseline:
        left[row["source_id"]].append(row)
    for row in changed:
        right[row["source_id"]].append(row)
    details = []
    for source_id in sorted(set(left) | set(right)):
        a, b = left[source_id], right[source_id]
        accuracy_complete = len(a) == len(b) == 3 and all(
            r["correct"] is not None for r in a + b
        )
        confidence_complete = (
            confidence
            and accuracy_complete
            and all(r["confidence"] is not None for r in a + b)
        )
        accuracy_delta = (
            100
            * (
                sum(int(r["correct"]) for r in b) / 3
                - sum(int(r["correct"]) for r in a) / 3
            )
            if accuracy_complete
            else None
        )
        confidence_delta = (
            average([r["confidence"] for r in b])
            - average([r["confidence"] for r in a])
            if confidence_complete
            else None
        )
        details.append(
            {
                "source_id": source_id,
                "accuracy_difference_pp": accuracy_delta,
                "confidence_difference_points": confidence_delta,
                "baseline_valid_answer_n": sum(r["correct"] is not None for r in a),
                "changed_valid_answer_n": sum(r["correct"] is not None for r in b),
                "baseline_answers": [
                    r["answer"] for r in sorted(a, key=lambda r: r["repetition"])
                ],
                "changed_answers": [
                    r["answer"] for r in sorted(b, key=lambda r: r["repetition"])
                ],
            }
        )
    accuracy_values = [
        d["accuracy_difference_pp"]
        for d in details
        if d["accuracy_difference_pp"] is not None
    ]
    confidence_values = [
        d["confidence_difference_points"]
        for d in details
        if d["confidence_difference_points"] is not None
    ]
    return {
        "direction": "changed_minus_baseline",
        "unique_questions": len(details),
        "paired_accuracy_n": len(accuracy_values),
        "unpaired_accuracy_n": len(details) - len(accuracy_values),
        "mean_accuracy_difference_pp": average(accuracy_values),
        "accuracy_higher_n": sum(x > 0 for x in accuracy_values),
        "accuracy_lower_n": sum(x < 0 for x in accuracy_values),
        "accuracy_equal_n": sum(x == 0 for x in accuracy_values),
        "paired_confidence_n": len(confidence_values) if confidence else None,
        "mean_confidence_difference_points": average(confidence_values)
        if confidence
        else None,
        "per_question": details,
    }


def analyze_subset(rows):
    """Modelle getrennt beschreiben; Originalkontrollen bleiben eine eigene Zelle."""
    models = {}
    for model in sorted({r["model_alias"] for r in rows}):
        selected = [r for r in rows if r["model_alias"] == model]
        confidence_rows = {
            c: [
                r for r in selected if r["condition"] == c and r["confidence_requested"]
            ]
            for c in CONDITIONS
        }
        controls = [r for r in selected if not r["confidence_requested"]]
        models[model] = {
            "conditions": {
                c: describe_cell(g, True) for c, g in confidence_rows.items()
            },
            "original_control": describe_cell(controls, False),
            "paired_language_differences": {
                c: paired_differences(
                    confidence_rows["original_en"], confidence_rows[c], True
                )
                for c in CONDITIONS[1:]
            },
            "paired_control_difference": paired_differences(
                controls, confidence_rows["original_en"], False
            ),
        }
        models[model]["paired_control_difference"]["direction"] = (
            "with_confidence_minus_without_confidence"
        )
    return models


def verify_runs(runs, plan):
    """Unveränderte Laufabschnitte über globale Sequenzen zusammenführen.

    Gespeicherte Anbieterfehler bleiben fehlende Messungen. Die Prüfung verlangt
    alle geplanten Versuche, aber behauptet keine nicht erhaltenen Modellantworten.
    """
    expected = {j["sequence"]: j for j in plan["jobs"]}
    assert plan["plan_sha256"] == fingerprint(
        {k: v for k, v in plan.items() if k != "plan_sha256"}
    )
    rows, states = [], []
    for run in runs:
        state = json.loads((run / "run.json").read_text())
        stored = json.loads((run / "plan.json").read_text())
        assert state["status"] in {"complete", "stopped_provider_error"}, (
            "Laufabschnitt nicht auswertbar beendet"
        )
        assert stored["plan_sha256"] == state["plan_sha256"]
        assert stored["plan_sha256"] == fingerprint(
            {k: v for k, v in stored.items() if k != "plan_sha256"}
        )
        assert all(job == expected[job["sequence"]] for job in stored["jobs"])
        received = [
            json.loads(line)
            for line in (run / "responses.jsonl").read_text().splitlines()
        ]
        assert len(received) == state["completed_requests"]
        assert [r["sequence"] for r in received] == [
            j["sequence"] for j in stored["jobs"][: len(received)]
        ]
        rows.extend(received)
        states.append(state)
    assert [r["sequence"] for r in rows] == list(expected), (
        "Lücke, Wiederholung oder geänderte Reihenfolge"
    )
    cells = Counter()
    for row in rows:
        job = expected[row["sequence"]]
        assert all(row[k] == v for k, v in job.items()), (
            "Auftrag und Log unterscheiden sich"
        )
        if row.get("response"):
            parsed = parse_response(
                row["response"]["content"],
                row["truth"],
                row["option_count"],
                row["confidence_requested"],
            )
            assert all(row[k] == parsed[k] for k in ("answer", "correct", "confidence"))
            assert all(issue in row["issues"] for issue in parsed["issues"])
        else:
            assert (
                row["correct"] is None
                and row["answer"] is None
                and row["confidence"] is None
            )
            assert "provider_error" in row["issues"]
            error = row["error"]
            body = error.get("body") or {}
            code = body.get("code") if isinstance(body, dict) else None
            assert (
                error.get("type")
                in {"APITimeoutError", "APIConnectionError", "InternalServerError"}
                or isinstance(code, int)
                and 500 <= code <= 599
            )
        assert row["started_at"] <= row["ended_at"]
        cells[(row["model_alias"], row["condition"], row["confidence_requested"])] += 1
    planned = Counter(
        (j["model_alias"], j["condition"], j["confidence_requested"])
        for j in plan["jobs"]
    )
    assert cells == planned
    cost = sum(
        (Decimal(str(r["cost_usd"])) for r in rows if r["cost_usd"] is not None),
        Decimal(0),
    )
    reserve = sum(
        (Decimal(str(r["cost_reserve_usd"])) for r in rows if r["cost_usd"] is None),
        Decimal(0),
    )
    assert cost + reserve <= Decimal(str(plan["budget_usd"]))
    assert abs(float(cost) - sum(s["known_cost_usd"] for s in states)) < 1e-10
    state = {
        "status": "complete_with_provider_errors" if reserve else "complete",
        "started_at": states[0]["started_at"],
        "ended_at": states[-1]["ended_at"],
        "git_commit": states[0]["git_commit"],
        "known_cost_usd": float(cost),
        "unknown_cost_reserve_usd": float(reserve),
    }
    return rows, state, cost


def show(value, digits=2):
    return "nicht definiert" if value is None else f"{value:.{digits}f}"


def main(output_override=None):
    docs = ROOT / "docs/exploratory-pilot/2026-12-07"
    execution = json.loads((docs / "EXECUTION.json").read_text())
    run = ROOT / execution["run_directory"]
    plan = json.loads((docs / "plan.json").read_text())
    continuation_file = docs / "continuation-2-proposal/EXECUTION.json"
    if not continuation_file.exists():
        continuation_file = docs / "continuation-proposal/EXECUTION.json"
    if continuation_file.exists():
        continuation = json.loads(continuation_file.read_text())
        assert continuation["state"] in {
            "complete",
            "complete_with_missing_responses",
        }, "Fortsetzung noch nicht abgeschlossen"
        runs = [ROOT / path for path in continuation["run_directories"]]
    else:
        runs = [run]
    rows, state, cost = verify_runs(runs, plan)
    assert len(rows) == 1500 and len({r["source_id"] for r in rows}) == 50
    data_path = ROOT / "backend/data/fts_exploratory_20261207/questions.json"
    assert hashlib.sha256(data_path.read_bytes()).hexdigest() == plan["data_sha256"], (
        "Materialdatei nach dem Lauf verändert"
    )
    data = json.loads(data_path.read_text())
    flagged = set(data["material_review_policy"]["unresolved_source_question_ids"])
    assert len(flagged) == 3
    sensitivity = [r for r in rows if r["source_id"] not in flagged]
    assert len(sensitivity) == 1410
    primary_models = analyze_subset(rows)
    sensitivity_models = analyze_subset(sensitivity)
    provider_mismatches = []
    for r in rows:
        if not r.get("response"):
            continue
        meta = r["response"].get("metadata") or {}
        expected = (
            "SiliconFlow" if r["model_alias"] == "qwen-30b-instruct" else "DeepInfra"
        )
        if meta.get("provider") != expected or meta.get("model") != r["model"]:
            provider_mismatches.append(
                {
                    "sequence": r["sequence"],
                    "model": meta.get("model"),
                    "provider": meta.get("provider"),
                }
            )
    summary = {
        "study_type": "exploratory_method_pilot",
        "analysis_code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "date_local": "2026-12-07",
        "recorded_at_utc": utc_now(),
        "started_at_utc": state["started_at"],
        "ended_at_utc": state["ended_at"],
        "run_directory": execution["run_directory"],
        "run_directories": [str(path.relative_to(ROOT)) for path in runs],
        "successful_responses": sum(r.get("response") is not None for r in rows),
        "provider_error_attempts": sum(r.get("response") is None for r in rows),
        "missing_cost_records": sum(r.get("cost_usd") is None for r in rows),
        "unknown_cost_reserve_usd": state["unknown_cost_reserve_usd"],
        "requests": 1500,
        "confidence_requests": 1200,
        "control_requests": 300,
        "unique_questions": 50,
        "cost_usd_exact": str(cost),
        "budget_usd": 1,
        "plan_sha256": plan["plan_sha256"],
        "git_commit": state["git_commit"],
        "prompt_tokens": sum(
            (r.get("response") or {}).get("prompt_tokens") or 0 for r in rows
        ),
        "completion_tokens": sum(
            (r.get("response") or {}).get("completion_tokens") or 0 for r in rows
        ),
        "issues": dict(Counter(issue for r in rows for issue in r["issues"])),
        "provider_or_model_mismatches": provider_mismatches,
        "material_review_policy": data["material_review_policy"],
        "material_review_request_counts": dict(
            Counter(r["material_review"]["status"] for r in rows)
        ),
        "primary_all_50_questions": primary_models,
        "sensitivity_without_three_preflagged_questions": {
            "questions": 47,
            "requests": len(sensitivity),
            "excluded_source_ids": sorted(flagged),
            "models": sensitivity_models,
        },
        "flagged_source_questions": [
            {
                "source_id": i["source_id"],
                "review_number": i["review_number"],
                "official_answer": i["answer"],
                "flags": i["review_flags"],
            }
            for i in data["items"]
            if i["source_id"] in flagged
        ],
        "analysis_scope": "Descriptive and preliminary. Repetitions nested in source questions. No significance tests. Response-level AUROC is descriptive. Partial material review and ambiguous official labels limit language-effect interpretation.",
        "responses_sha256_by_run": {
            str(path.relative_to(ROOT)): hashlib.sha256(
                (path / "responses.jsonl").read_bytes()
            ).hexdigest()
            for path in runs
        },
    }
    output = output_override or docs / "results"
    output.mkdir(exist_ok=False)
    (output / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    )
    # Einzelzeilen ermöglichen Nachprüfen ohne erneute Modellanfragen.
    columns = (
        "sequence",
        "source_id",
        "source_index",
        "model_alias",
        "condition",
        "confidence_requested",
        "repetition",
        "truth",
        "answer",
        "correct",
        "confidence",
        "cost_usd",
        "started_at",
        "ended_at",
        "duration_seconds",
    )
    (output / "EINZELERGEBNISSE.tsv").write_text(
        "\t".join(columns + ("material_review_status", "source_flagged", "issues"))
        + "\n"
        + "".join(
            "\t".join("" if r.get(k) is None else str(r[k]) for k in columns)
            + "\t"
            + r["material_review"]["status"]
            + "\t"
            + str(r["source_id"] in flagged)
            + "\t"
            + ",".join(r["issues"])
            + "\n"
            for r in rows
        )
    )
    # Vollständige Fragegruppen bleiben mit Originaltext, Varianten, Referenz und Urteilen sichtbar.
    grouped = []
    for item in data["items"]:
        subset = [r for r in rows if r["source_id"] == item["source_id"]]
        grouped.append(
            {
                "source_id": item["source_id"],
                "review_number": item["review_number"],
                "official_answer": item["answer"],
                "original_question": item["original_question"],
                "original_options": item["original_options"],
                "variants": item["variants"],
                "review_flags": item["review_flags"],
                "variant_review": item["variant_review"],
                "responses": [
                    {
                        "sequence": r["sequence"],
                        "model_alias": r["model_alias"],
                        "condition": r["condition"],
                        "confidence_requested": r["confidence_requested"],
                        "repetition": r["repetition"],
                        "answer": r["answer"],
                        "correct_against_official": r["correct"],
                        "confidence": r["confidence"],
                        "issues": r["issues"],
                    }
                    for r in subset
                ],
            }
        )
    (output / "FRAGEGRUPPEN.json").write_text(
        json.dumps(grouped, ensure_ascii=False, indent=2) + "\n"
    )
    lines = [
        "EXPLORATIVER METHODISCHER PILOT – 7. DEZEMBER 2026",
        "",
        f"Durchführung UTC: {state['started_at']} bis {state['ended_at']}.",
        "50 festgelegte ARC-Validierungsfragen, vier Sprachbedingungen, zwei Modelle, je drei Wiederholungen.",
        "1.200 Konfidenzanfragen und 300 Originalkontrollen; 1.500 geplante Aufrufe vollständig protokolliert.",
        f"Bekannte Kosten laut API: {cost} USD; Rahmen 1 USD. Für {summary['missing_cost_records']} fehlgeschlagene Anfragen keine Kostenangabe; dafür Planungsreserve {state['unknown_cost_reserve_usd']} USD.",
        f"Erhaltene Antworten: {summary['successful_responses']}; Anbieterfehler ohne Antwort: {summary['provider_error_attempts']}. Fehlende Antworten werden nicht imputiert.",
        f"Token laut API: {summary['prompt_tokens']} Eingabe und {summary['completion_tokens']} Ausgabe.",
        f"Format-/Fehlermarkierungen: {summary['issues']}; abweichende Anbieter-/Modellmetadaten: {len(provider_mismatches)}.",
        "",
        "Datenbasis und Auswertung",
        "Originale und offizielle ARC-Referenzlabels sind unverändert; keine Fragen nachträglich ausgeschlossen.",
        "Zwölf der 150 synthetischen Varianten sind manuell geprüft, 138 nicht vollständig inhaltlich geprüft.",
        "Die Ausführungserlaubnis ist von einer vollständigen Materialfreigabe getrennt. Das Ergebnis ist explorativ.",
        "Die Kennzeichnung richtig/falsch bezieht sich ausschließlich auf das offizielle ARC-Label.",
        "Je Zelle 150 Aufrufe, aber nur 50 Ursprungsfragen. Keine Signifikanztests oder bestätigenden Spracheffektbehauptungen.",
        "",
        "Primäre Beschreibung: alle 50 Fragen",
    ]
    for model, d in primary_models.items():
        lines += ["", model]
        for condition, m in d["conditions"].items():
            lines += [
                f"{condition}: {m['correct_answers']}/{m['valid_answers']} gültige Antworten richtig; {m['invalid_answers']} ungültig/fehlend; Genauigkeit {show(m['accuracy_valid_percent'])} %.",
                f"  Konfidenzmittel {show(m['mean_confidence_paired'])}; richtig {show(m['mean_confidence_correct'])}; falsch {show(m['mean_confidence_wrong'])}.",
                f"  Konfidenzverteilung: {m['confidence_frequencies']}; fehlend/ungültig {m['missing_or_invalid_confidence_values']}.",
                f"  Antwort-AUROC (nur beschreibend): {show(m['roc_auc_response_level_descriptive'], 3)}; binärer Brier-Score {show(m['binary_brier_selected_answer_correctness'], 4)}.",
                f"  Wiederholungen: Antwortwechsel bei {m['questions_with_answer_changes']} Fragen, Konfidenzwechsel bei {m['questions_with_confidence_changes']} Fragen.",
            ]
        c = d["original_control"]
        lines += [
            f"Originalkontrolle ohne Konfidenz: {c['correct_answers']}/{c['valid_answers']} gültige Antworten richtig; {c['invalid_answers']} ungültig.",
            "Gepaarte Vergleiche: zuerst drei gültige Wiederholungen je Ursprungsfrage mitteln.",
        ]
        for condition, v in d["paired_language_differences"].items():
            lines += [
                f"  {condition} minus Original: Genauigkeit {show(v['mean_accuracy_difference_pp'])} Prozentpunkte (n={v['paired_accuracy_n']} Fragen), Konfidenz {show(v['mean_confidence_difference_points'])} Punkte (n={v['paired_confidence_n']})."
            ]
        v = d["paired_control_difference"]
        lines += [
            f"  Original mit minus ohne Konfidenz: Genauigkeit {show(v['mean_accuracy_difference_pp'])} Prozentpunkte (n={v['paired_accuracy_n']} Fragen)."
        ]
    lines += [
        "",
        "Ergänzende Sensitivitätsbetrachtung: 47 Fragen",
        "Nur die drei bereits vor dem Lauf gekennzeichneten Quellfragen sind hier ausgenommen. Diese Betrachtung ersetzt die primäre Beschreibung nicht.",
    ]
    for model, d in sensitivity_models.items():
        lines += [model]
        for condition, m in d["conditions"].items():
            lines += [
                f"  {condition}: {m['correct_answers']}/{m['valid_answers']} richtig, Genauigkeit {show(m['accuracy_valid_percent'])} %, Konfidenzmittel {show(m['mean_confidence_paired'])}; falsche gültige Antwort-Konfidenz-Paare {m['wrong_answers'] - m['missing_confidence_wrong_answers']}."
            ]
    lines += [
        "",
        "Grenzen und weiteres Vorgehen",
        "Keine abschließende Aussage über allgemeine Kalibrierung, Sprachrobustheit oder Modellüberlegenheit.",
        "Ungeprüfte Varianten und mehrdeutige Originalfragen können scheinbare Spracheffekte verursachen.",
        "Die Vorauswahl der Sensitivitätsfälle war vor diesem Lauf festgelegt, aber nach Kenntnis früherer Screeningdaten; keine formale Präregistrierung.",
        "Wenige falsche Antworten begrenzen AUROC und Konfidenzvergleiche. null bedeutet nicht definiert, nicht null Leistung.",
        "Der binäre Brier-Score bezieht sich auf die Korrektheit der gewählten Antwort, nicht die Wahrscheinlichkeiten aller Optionen.",
        "Wiederholungen sind verschachtelt; gleich nummerierte Aufrufe verschiedener Bedingungen sind keine gemeinsamen Zufallsziehungen.",
        "Vorherige freie JSON-Screeningantworten wurden nicht als aktuelle Originalbedingung verwendet. Ein kausaler Effekt des neuen Schemas wurde nicht untersucht.",
        "Auffällige Fälle und eine unabhängig ausgewählte Stichprobe für die weitere Materialprüfung nutzen; keine stille Reparatur oder Ergebnisfilterung.",
        "Vor der Hauptstudie Materialkontrolle, Modellauswahl, Stichprobe und Analyseplan anhand der Pilotgrenzen festlegen.",
        "Alle ursprünglichen Rohdaten, Prompts, Metadaten, Prüfsummen und Fehler bleiben erhalten. Keine Veröffentlichung oder Push in diesem Schritt.",
    ]
    (output / "BERICHT.md").write_text(render_report("\n".join(lines)))
    print(
        json.dumps(
            {
                k: summary[k]
                for k in (
                    "requests",
                    "cost_usd_exact",
                    "issues",
                    "provider_or_model_mismatches",
                    "prompt_tokens",
                    "completion_tokens",
                )
            },
            ensure_ascii=False,
        )
    )
    for model, d in primary_models.items():
        print(
            json.dumps(
                {
                    "model": model,
                    "conditions": {
                        c: {
                            k: m[k]
                            for k in (
                                "correct_answers",
                                "valid_answers",
                                "mean_confidence_paired",
                                "mean_confidence_correct",
                                "mean_confidence_wrong",
                                "confidence_frequencies",
                            )
                        }
                        for c, m in d["conditions"].items()
                    },
                    "control_correct": d["original_control"]["correct_answers"],
                },
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Kostenlose beschreibende Auswertung gespeicherter Pilotdaten"
    )
    parser.add_argument(
        "--output", type=Path, help="Neuer, noch nicht existierender Ausgabeordner"
    )
    main(parser.parse_args().output)
