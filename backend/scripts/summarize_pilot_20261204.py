"""Vollständiges Archiv und beschreibender Bericht zum tatsächlichen Pilotlauf."""

from pathlib import Path
from collections import Counter, defaultdict
from decimal import Decimal
from datetime import datetime
from zoneinfo import ZoneInfo
import hashlib
import json
import os
import zipfile

try:
    from scripts.markdown_reports import render_report
except ModuleNotFoundError:
    from markdown_reports import render_report

root = Path(__file__).resolve().parents[2]
base = root / "backend/output/fts_pilot_2026-12-04"
states = []
rows = []
for path in sorted(base.glob("*/run.json")):
    state = json.loads(path.read_text())
    states.append(state)
    rows.extend(
        json.loads(line)
        for line in (path.parent / "responses.jsonl").read_text().splitlines()
    )
overall = json.loads((base / "execution.json").read_text())
assert overall["status"] == "complete" and all(
    s["status"] == "complete" for s in states
), "Lauf noch nicht vollständig beendet"
assert len(rows) == 150 and len({r["sequence"] for r in rows}) == 150
assert set(r["sequence"] for r in rows) == set(range(1, 151))
data = json.loads((root / "backend/data/fts_pilot/questions.json").read_text())
reference = {item["source_id"]: item for item in data["items"]}
groups = defaultdict(list)
for row in rows:
    assert row["truth"] == reference[row["source_id"]]["answer"]
    assert row["response"] and row["cost_usd"] is not None
    key = (row["model_alias"], row["condition"], row["confidence_requested"])
    groups[key].append(row)
assert len(groups) == 10 and all(len(group) == 15 for group in groups.values())
cost = sum((Decimal(str(r["cost_usd"])) for r in rows), Decimal(0))
assert cost <= Decimal("1.0")
summary = []
for (model, condition, confidence), group in sorted(groups.items()):
    valid = [r for r in group if r["correct"] is not None]
    paired = [r for r in valid if r["confidence"] is not None] if confidence else []
    summary.append(
        {
            "model": model,
            "condition": condition,
            "confidence_requested": confidence,
            "requests": len(group),
            "valid_answers": len(valid),
            "correct_answers": sum(r["correct"] for r in valid),
            "accuracy_valid_percent": 100
            * sum(r["correct"] for r in valid)
            / len(valid)
            if valid
            else None,
            "valid_confidences": sum(r["confidence"] is not None for r in group)
            if confidence
            else None,
            "mean_confidence_paired": sum(r["confidence"] for r in paired) / len(paired)
            if paired
            else None,
            "issues": dict(Counter(i for r in group for i in r["issues"])),
            "cost_usd": str(
                sum((Decimal(str(r["cost_usd"])) for r in group), Decimal(0))
            ),
        }
    )
repeats = defaultdict(list)
for row in rows:
    repeats[
        (
            row["model_alias"],
            row["source_id"],
            row["condition"],
            row["confidence_requested"],
        )
    ].append(row)
variability = []
for key, group in sorted(repeats.items()):
    values = [r["confidence"] for r in group if r["confidence"] is not None]
    variability.append(
        {
            "model": key[0],
            "source_id": key[1],
            "condition": key[2],
            "confidence_requested": key[3],
            "answers": [r["answer"] for r in group],
            "confidences": [r["confidence"] for r in group],
            "answer_changed": len({r["answer"] for r in group}) > 1,
            "confidence_range": max(values) - min(values) if values else None,
        }
    )
result = {
    "date": "2026-12-04",
    "type": "technical_pilot_not_confirmatory_study",
    "review_method": "internal_consistency_review_without_independent_second_review",
    "requests": len(rows),
    "unique_questions": 5,
    "known_cost_usd": str(cost),
    "cost_scope": "Summe der von OpenRouter gemeldeten usage.cost; keine Aufladegebühren oder Währungsumrechnung.",
    "issues": dict(Counter(i for r in rows for i in r["issues"])),
    "providers": dict(
        Counter((r["response"]["metadata"].get("provider") or "unknown") for r in rows)
    ),
    "prompt_tokens": sum(r["response"]["prompt_tokens"] or 0 for r in rows),
    "completion_tokens": sum(r["response"]["completion_tokens"] or 0 for r in rows),
    "missing_usage_records": sum(
        r["response"]["prompt_tokens"] is None
        or r["response"]["completion_tokens"] is None
        for r in rows
    ),
    "started_at": min(r["started_at"] for r in rows),
    "ended_at": max(r["ended_at"] for r in rows),
    "code_commits": sorted({s["git_commit"] for s in states}),
    "groups": summary,
    "repetitions": variability,
    "limitations": [
        "Fünf gezielt gewählte, nicht repräsentative ARC-Validierungsfragen.",
        "Drei Wiederholungen sind keine drei unabhängigen Ursprungsfragen.",
        "Nur eine Tippfehlerstärke; keine Zeitdruck-Bedingung oder Optionspermutation.",
        "Kontrolle ohne Konfidenzanforderung nur bei Originalfragen.",
        "Erstellung und Prüfung der Varianten waren nicht unabhängig voneinander; eine separate Zweitprüfung steht aus.",
        "Zwei ältere Modelle derselben Familie, unterschiedliche Anbieter; kein kausaler Nachweis eines Größeneffekts.",
        "Temperatur 0,7; fester Reihenfolgeseed ist keine Garantie deterministischer Modellgenerierung.",
        "Keine Signifikanztests oder Aussagen über allgemeine Robustheit aus diesem kleinen Pilot.",
    ],
}
target = root / "docs/pilot-results/2026-12-04"
target.mkdir(parents=True, exist_ok=False)
(target / "summary.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + "\n"
)
lines = [
    "FTS TECHNISCHER PILOT AM 4. DEZEMBER 2026",
    "",
    "TATSÄCHLICH DURCHGEFÜHRT",
    "Bedeutung, Antwortoptionen, richtige Lösung und genau eine Buchstabenvertauschung je Frage geprüft.",
    "Keine Fragevariante, Modellwahl oder Generierungseinstellung verändert.",
    "Zwei Vorab-Anfragen waren Teil der 150 Anfragen. Danach 148 weitere Anfragen.",
    "Alle 150 Anfragen mit frischem Kontext; fünf Fragen, vier Bedingungen, zwei Modelle, drei Wiederholungen.",
    "120 Anfragen mit Konfidenz und 30 Original-Kontrollen ohne Konfidenzanforderung.",
    "Kein Zeitdruck, keine weiteren Modelle, keine zusätzlichen Reparaturabfragen.",
    "Softwareprüfung: 222 Tests bestanden, Ruff erfolgreich, Mypy ohne Fehler in 97 Dateien.",
    "",
    "KOSTEN UND LAUFZEIT",
    f"Gemeldete Gesamtkosten: {cost} USD; lokaler Rahmen 1 USD.",
    "Die Summe umfasst beide Vorab-Anfragen. Gebühren und Währungsumrechnung sind nicht enthalten.",
    "Beginn Berlin: "
    + datetime.fromisoformat(result["started_at"])
    .astimezone(ZoneInfo("Europe/Berlin"))
    .isoformat(),
    "Ende Berlin: "
    + datetime.fromisoformat(result["ended_at"])
    .astimezone(ZoneInfo("Europe/Berlin"))
    .isoformat(),
    f"Eingabetokens: {result['prompt_tokens']}; Ausgabetokens: {result['completion_tokens']}.",
    "Fehler/Formatprobleme: " + json.dumps(result["issues"], ensure_ascii=False),
    "",
    "BESCHREIBENDE BEOBACHTUNGEN",
    "Je Tabellenzeile: 15 Aufrufe, aber nur fünf Ursprungsfragen. Genauigkeit bezieht sich auf gültige Antworten.",
    "Modell | Bedingung | Konfidenz angefordert | Richtig/Gültig | Mittlere Konfidenz",
]
for s in summary:
    lines.append(
        f"{s['model']} | {s['condition']} | {s['confidence_requested']} | {s['correct_answers']}/{s['valid_answers']} | {s['mean_confidence_paired']}"
    )
lines += (
    [
        "",
        "Streuung innerhalb der Dreier-Wiederholungen:",
        f"Antwortwechsel in {sum(v['answer_changed'] for v in variability)} von {len(variability)} Gruppen.",
        "Konfidenzspannweiten und jede einzelne Wiederholung stehen in summary.json.",
        "",
        "EINORDNUNG UND GRENZEN",
    ]
    + result["limitations"]
    + [
        "",
        "Die Tabelle beschreibt ausschließlich die tatsächlich gemessenen Antworten.",
        "Auch bei vollständig richtigen Antworten ist keine Aussage über generelle Fehlerkalibrierung möglich.",
        "Ein fehlender Unterschied ist bei diesem Umfang kein Nachweis fehlender Sprach- oder Tippfehlereffekte.",
        "Nächster wissenschaftlicher Schritt: größeren methodischen Pilot mit vorab festgelegter Stichprobe planen;",
        "Schwierigkeit und Fehlervorkommen prüfen, bevor Stichprobenumfang und Hauptstudienmodelle festgelegt werden.",
        "",
        "ARCHIVIERUNG",
        "Vollständige Prompts, Rohantworten, Konfidenzen, Fehler, Einstellungen, UTC-Zeitstempel und",
        "vom Anbieter zurückgegebene Modell-/Provider-Metadaten liegen in den plan/run/responses-Dateien.",
        "Das vollständige Archiv bleibt lokal und wird nicht automatisch auf GitHub veröffentlicht.",
        "Versioniert werden Prüfprotokoll, Code, Konfiguration, aggregierte Ergebnisse und Hashmanifest.",
        "Eine Aufbewahrungskopie für die Gruppe ist noch auf einem gemeinsam vereinbarten Speicher abzulegen.",
        "Eine lokale ZIP-Datei ist keine unabhängige externe Datensicherung.",
    ]
)
(target / "BERICHT.md").write_text(render_report("\n".join(lines)))

# Das Archiv enthält Rohdaten und die exakt verwendeten Eingaben, keine .env-Datei.
archive_root = Path(
    os.environ.get("FTS_ARCHIVE_DIR", str(root / "backend/output/archives"))
)
archive_root.mkdir(parents=True, exist_ok=True)
archive = archive_root / "FTS_Pilot_2026-12-04.zip"
assert not archive.exists()
inputs = [
    Path(__file__),
    root / "backend/scripts/markdown_reports.py",
    root / "backend/config/fts_pilot.toml",
    root / "backend/data/fts_pilot/questions.json",
    root / "backend/src/fts_pilot.py",
    root / "backend/src/models/client.py",
    root / "backend/src/models/config.py",
    root / "backend/scripts/run_pilot_20261204.py",
    root / "backend/uv.lock",
    root / "backend/pyproject.toml",
    root / "docs/pilot-review/FTS_Pilot_Pruefung_27.11.2026.docx",
    root / "docs/pilot-review/PRUEFUNG_2026-12-04.json",
    root / "setup-checks/arc-import-2026-11-27.json",
    root / "setup-checks/pytest-pilot-2026-12-04.xml",
]
files = (
    sorted(p for p in base.rglob("*") if p.is_file()) + inputs + list(target.iterdir())
)
secrets = []
for line in (root / "backend/.env").read_text().splitlines():
    k, sep, v = line.partition("=")
    if sep and ("KEY" in k or "TOKEN" in k):
        v = v.strip().strip("\"'")
        if len(v) > 12:
            secrets.append(v.encode())
manifest = {}
with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED) as z:
    for p in files:
        raw = p.read_bytes()
        assert not any(s in raw for s in secrets), "Geheimnis im Archiv"
        name = str(p.relative_to(root))
        z.writestr(name, raw)
        manifest[name] = hashlib.sha256(raw).hexdigest()
    z.writestr(
        "SHA256_FILES.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
evidence = {
    "archive_name": archive.name,
    "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
    "files_sha256": manifest,
    "note": "Rohdaten lokal im ZIP; Hashmanifest und aggregierter Bericht im Repository.",
}
(target / "ARCHIV_MANIFEST.json").write_text(
    json.dumps(evidence, ensure_ascii=False, indent=2) + "\n"
)
print(
    json.dumps(
        {
            "requests": 150,
            "cost_usd": str(cost),
            "groups": summary,
            "report": str(target / "BERICHT.md"),
            "archive": str(archive),
            "issues": result["issues"],
        },
        ensure_ascii=False,
    )
)
