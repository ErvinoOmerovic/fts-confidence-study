"""Erzeugt Markdown-Lesefassungen vorhandener FTS-Berichte, ohne Modellaufrufe.

Die TXT-Dateien bleiben unveränderte historische Quellen. Es werden nur die
zugehörigen MD-Dateien aktualisiert. Der Parameter --check prüft die Aktualität,
ohne etwas zu schreiben. Die numerische Auswertung wird nicht erneut berechnet.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PILOT = Path("docs/exploratory-pilot/2026-12-07")
MODELS = {"qwen-30b-instruct": "Qwen3 30B", "qwen-235b-instruct": "Qwen3 235B"}
CONDITIONS = {
    "original_en": "Original EN",
    "translation_de": "Übersetzung DE",
    "paraphrase_en": "Umformulierung EN",
    "typo_en": "Tippfehler EN",
}
HEADINGS = {
    "Ergebnis", "Kosten", "Was daraus folgt", "Was offen bleibt", "Nachvollziehbarkeit",
    "Stand des größeren Piloten", "Datengrundlage", "Konfiguration", "Quellstand",
    "Laufabschnitte und Fehler", "Neue Datenerhebung", "Wissenschaftliche Einordnung",
    "Datenbasis und Auswertung", "Primäre Beschreibung: alle 50 Fragen",
    "Ergänzende Sensitivitätsbetrachtung: 47 Fragen", "Grenzen und weiteres Vorgehen",
    "Technische Durchführbarkeit", "Antwortgenauigkeit und Konfidenz",
    "Bedeutung der Sensitivitätsbetrachtung", "Aussagegrenzen", "Konkrete nächste Entscheidungen",
    "Reproduktion im PyCharm-Terminal, Arbeitsordner backend",
    "Kostenlose Auswertung bereits gespeicherter Rohdaten",
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pilot_summary(root: Path) -> dict:
    # Die Einordnung gehört zu dieser archivierten Auswertung. Bei einer neuen
    # Datenversion muss auch der begleitende Text erneut fachlich geprüft werden.
    path = root / PILOT / "results/summary.json"
    expected = "a38c267d74f32c4614f5028ce9c9d16ac9d4be1d1c45cfaf65be6875199c75ff"
    if sha(path) != expected:
        raise SystemExit("Die Pilot-Auswertung wurde verändert. Vor dem Export eine neue Berichtsversion mit geprüfter Einordnung vorbereiten.")
    return json.loads(path.read_text())


def fmt(value: float, digits: int = 2, signed: bool = False) -> str:
    return format(value, f"+.{digits}f" if signed else f".{digits}f").replace(".", ",")


def md_table(headers: list[str], rows: list[list], numeric: tuple[int, ...] = ()) -> str:
    # Zellenumbrüche und senkrechte Striche dürfen die Markdown-Tabelle nicht zerlegen.
    def cell(value):
        return str(value).replace("|", "\\|").replace("\n", "<br>")
    lines = ["| " + " | ".join(headers) + " |"]
    lines.append("| " + " | ".join("---:" if i in numeric else "---" for i in range(len(headers))) + " |")
    lines.extend("| " + " | ".join(cell(c) for c in row) + " |" for row in rows)
    return "\n".join(lines) + "\n"


def historical_markdown(source: Path) -> str:
    # Inhaltliche Aussagen bleiben dem datierten Original zugeordnet, auch wenn
    # spätere Projektentscheidungen einen damaligen Plan inzwischen überholt haben.
    lines = source.read_text(encoding="utf-8").splitlines()
    title = lines[0].strip()
    result = [f"# {title}", "", f"> Lesefassung des dokumentierten Stands in [{source.name}]({source.name}). "
              "Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.", ""]
    if source.name == "ZWISCHENSTAND.txt":
        result += ["> **Historischer Zwischenstand.** Der abgeschlossene Lauf ist in [STATUS_FINAL.json](STATUS_FINAL.json) dokumentiert.", ""]
    code = False
    for line in lines[1:]:
        clean = line.strip()
        command = clean.startswith(("uv run ", "uv sync ", "python ", "python3 ", "cd "))
        if command and not code:
            result += ["", "```bash"]
            code = True
        if not command and code:
            result += ["```", ""]
            code = False
        if command:
            result.append(clean)
        elif clean in HEADINGS or clean in MODELS:
            result += ["", "## " + MODELS.get(clean, clean), ""]
        elif clean and clean.isupper() and len(clean) < 110 and not clean.startswith(("http", "SHA", "API-")):
            result += ["", "## " + clean, ""]
        elif re.match(r"^\d+ [A-ZÄÖÜ]", clean):
            result += ["", "## " + clean, ""]
        elif clean.startswith("qwen-") and "Frage " in clean:
            result += ["", "### " + clean, ""]
        elif re.match(r"^(original_en|translation_de|paraphrase_en|typo_en):", clean):
            label, rest = clean.split(":", 1)
            result += ["", f"**{CONDITIONS[label]}:**{rest}  "]
        else:
            # Bestehende Listen und Absatzgrenzen bleiben erhalten; normale
            # Zeilenumbrüche innerhalb eines Absatzes werden in Markdown umbrochen.
            result.append(line)
    if code:
        result += ["```", ""]
    result += ["", f"<!-- TXT-SHA256: {sha(source)} -->", ""]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(result))


def pilot_report(root: Path) -> str:
    r = root / PILOT / "results"
    s = pilot_summary(root)
    compact = json.loads((r / "KOMPAKT.json").read_text())
    models = s["primary_all_50_questions"]
    # Die kompakte Datei ist ein zweiter Abgleich, keine zweite Datenquelle.
    assert compact["requests"] == s["requests"] == 1500
    assert compact["responses"] == s["successful_responses"] == 1498
    for model in MODELS:
        for condition in CONDITIONS:
            for key, value in compact["models"][model]["conditions"][condition].items():
                assert models[model]["conditions"][condition][key] == value

    parts = ["# Explorativer methodischer Pilot vom 7. Dezember 2026", "",
             "Der Lauf ist abgeschlossen: **1.500 Anfragen protokolliert, 1.498 Modellantworten erhalten, zwei Antworten nach Anbieterfehlern fehlend.** "
             "Alle erhaltenen Antworten erfüllten das verlangte Format. Die Ergebnisse sind explorativ; die Hauptstudie wurde noch nicht durchgeführt.", "",
             "[Einordnung und nächste Entscheidungen](ERKENNTNISSE.md) · [Vollständige Kennzahlen](summary.json) · [Reproduktion](../REPRODUKTION.md)", "",
             "## Durchführung und Kosten", "",
             md_table(["Merkmal", "Dokumentierter Wert"], [
                 ["Ursprungsfragen", s["unique_questions"]],
                 ["Anfragen mit Konfidenz / ohne Konfidenz", f"{s['confidence_requests']} / {s['control_requests']}"],
                 ["Erhaltene / fehlende Antworten", f"{s['successful_responses']} / {s['provider_error_attempts']}"],
                 ["Bekannte Kosten laut API", s["cost_usd_exact"].replace(".", ",") + " USD"],
                 ["Reserve für Fehlanfragen ohne Kostenangabe", str(s["unknown_cost_reserve_usd"]).replace(".", ",") + " USD; keine gemessene Gebühr"],
                 ["Vorgesehener Kostenrahmen", "1 USD"],
                 ["Eingabe- / Ausgabetoken laut API", f"{s['prompt_tokens']} / {s['completion_tokens']}"],
             ]),
             "Anfrage 249 endete mit HTTP 502, Anfrage 847 mit einer Zeitüberschreitung. Nach dokumentierter Freigabe wurden jeweils nur unversuchte Anfragen fortgesetzt. "
             "Keine Fehlanfrage wurde wiederholt; keine fehlende Antwort wurde ersetzt oder als fachlich falsch gezählt. Anbieter und Modell blieben wie geplant.", "",
             "Durchführung: 07.12.2026, 09:47:32 bis 10:33:17 Uhr (Europe/Berlin; UTC+1).", "",
             "## Datenbasis und Aussagebereich", "",
             "50 zufällig ausgewählte ARC-Challenge-Validierungsfragen, vier Sprachbedingungen, zwei Modelle und drei Wiederholungen. "
             "Zusätzliche Kontrollen verwenden nur das englische Original ohne Konfidenzanforderung. Die offizielle ARC-Referenz und alle Ursprungsfragen bleiben unverändert.", "",
             "**Zwölf von 150 erzeugten Varianten sind manuell geprüft; 138 sind nicht vollständig inhaltlich geprüft.** "
             "Die Kennzeichnung richtig/falsch bezieht sich auf das offizielle ARC-Label. 150 Aufrufe je Zelle entsprechen 50 Ursprungsfragen mit drei verschachtelten Wiederholungen, nicht 150 unabhängigen Fragen.", "",
             "## Primäre Ergebnisse: alle 50 Fragen", ""]
    for model, name in MODELS.items():
        m = models[model]
        parts += [f"### {name}", ""]
        rows = []
        diagnostics = []
        for cond, label in CONDITIONS.items():
            c = m["conditions"][cond]
            rows.append([label, f"{c['correct_answers']}/{c['valid_answers']}", c["invalid_answers"], fmt(c["accuracy_valid_percent"]) + " %", fmt(c["mean_confidence_paired"]), fmt(c["mean_confidence_correct"]), fmt(c["mean_confidence_wrong"])])
            diagnostics.append([label, fmt(c["roc_auc_response_level_descriptive"], 3), fmt(c["binary_brier_selected_answer_correctness"], 4), c["questions_with_answer_changes"], c["questions_with_confidence_changes"], "; ".join(f"{v}: {n}" for v, n in c["confidence_frequencies"].items())])
        parts += [md_table(["Bedingung", "Richtig / gültig", "Fehlend", "Genauigkeit", "Ø Konfidenz", "Ø bei richtig", "Ø bei falsch"], rows, (2,3,4,5,6)),
                  md_table(["Bedingung", "AUROC", "Brier", "Fragen mit Antwortwechsel", "Fragen mit Konfidenzwechsel", "Konfidenzverteilung (Wert: Anzahl)"], diagnostics, (1,2,3,4))]
    parts += ["Die Konfidenzskala reicht von 0 bis 100. AUROC beschreibt die Trennung richtiger und falscher Antworten durch die Konfidenz "
              "(0,5: keine Trennung; 1: vollständige Trennung). Der binäre Brier-Score verwendet die auf 0 bis 1 umgerechnete Konfidenz für die Korrektheit der gewählten Antwort, "
              "keine vollständige Verteilung über alle Optionen. Kleinere Brier-Werte sind günstiger. Beide Kennzahlen sind hier nur beschreibend auf Antwortebene.", "",
              "## Gepaarte Vergleiche zur Originalbedingung", "",
              "Zuerst werden die drei gültigen Wiederholungen je Ursprungsfrage gemittelt. Nur vollständige Dreiergruppen auf beiden Seiten werden verglichen. "
              "Eine Differenz ist **Variante minus Original**. Bei fehlenden Messungen sinkt die Zahl vollständiger Fragepaare.", ""]
    pairs = []
    controls = []
    for model, name in MODELS.items():
        for cond in list(CONDITIONS)[1:]:
            p = models[model]["paired_language_differences"][cond]
            pairs.append([name, CONDITIONS[cond], fmt(p["mean_accuracy_difference_pp"], signed=True), fmt(p["mean_confidence_difference_points"], signed=True), p["paired_accuracy_n"]])
        c = models[model]["original_control"]
        p = models[model]["paired_control_difference"]
        controls.append([name, f"{c['correct_answers']}/{c['valid_answers']}", c["invalid_answers"], fmt(p["mean_accuracy_difference_pp"], signed=True), p["paired_accuracy_n"]])
    parts += [md_table(["Modell", "Variante", "Δ Genauigkeit (Prozentpunkte)", "Δ Konfidenz (Punkte)", "Fragepaare"], pairs, (2,3,4)),
              "## Originalkontrolle ohne Konfidenz", "",
              md_table(["Modell", "Richtig / gültig", "Fehlend", "Mit minus ohne Konfidenz (Prozentpunkte)", "Fragepaare"], controls, (2,3,4)),
              "Das fehlende Konfidenzfeld der Kontrolle ist beabsichtigt und kein Formatfehler. Die Kontrollunterschiede sind keine bestätigten allgemeinen Effekte der Konfidenzanforderung.", "",
              "## Ergänzende Sensitivitätsbetrachtung: 47 Fragen", "",
              "Hier werden ausschließlich die drei bereits vor diesem Lauf markierten Quellen ausgenommen: `Mercury_7171938` (Frage 3), `Mercury_7044100` (20) und `Mercury_7144795` (35). "
              "Diese Betrachtung ersetzt die primäre Beschreibung mit allen 50 Fragen nicht und bestätigt keine alternativen Referenzlabels. "
              "Die Markierungen entstanden bei bereits bekannten früheren Screeningdaten; es besteht keine externe Präregistrierung.", ""]
    rows = []
    for model, name in MODELS.items():
        for cond, label in CONDITIONS.items():
            c = s["sensitivity_without_three_preflagged_questions"]["models"][model]["conditions"][cond]
            rows.append([name, label, f"{c['correct_answers']}/{c['valid_answers']}", fmt(c["accuracy_valid_percent"]) + " %", fmt(c["mean_confidence_paired"]), c["wrong_answers"]])
    parts += [md_table(["Modell", "Bedingung", "Richtig / gültig", "Genauigkeit", "Ø Konfidenz", "Falsche Antworten"], rows, (3,4,5)),
              "## Grenzen", "",
              "- Nur 50 Ursprungsfragen und zwei Modelle derselben Qwen-Familie; keine allgemeine Modellrangfolge oder Übertragung auf alle Fachgebiete.\n"
              "- Unvollständig geprüfte Varianten und mehrdeutige Originalfragen können beobachtete Unterschiede mitverursachen.\n"
              "- Wenige falsche Antworten begrenzen Konfidenzdiagnostik und AUROC. Ohne beide Antwortklassen wäre AUROC nicht definiert.\n"
              "- Keine Signifikanztests oder bestätigten kausalen Spracheffekte. Wiederholungen derselben Frage sind abhängig.\n"
              "- Frühere Screeningantworten wurden nicht als aktuelle Originalbedingung übernommen. Ein kausaler Effekt des JSON-Schemas wurde nicht untersucht.\n"
              "- Reihenfolge und Auswertung sind nachvollziehbar; spätere stochastische API-Antworten sind nicht bitidentisch garantiert.", "",
              "## Nachweise", "",
              "- [Unveränderter TXT-Bericht](BERICHT.txt) und [vollständige Auswertung](summary.json)\n"
              "- [Alle Einzelversuche](EINZELERGEBNISSE.tsv) und [Fragegruppen](FRAGEGRUPPEN.json)\n"
              "- [Vorabplan](../VORABPLAN.md), [Chronologie](../CHRONOLOGIE.json) und [Endstatus](../STATUS_FINAL.json)\n"
              "- [Gezielte Prüfliste nach dem Lauf](PRUEFHINWEISE_NACH_PILOT.md)\n"
              "- [Nachweis der Offline-Reproduktion](REPRODUKTIONSPRUEFUNG.json)", "",
              f"<!-- summary.json SHA256: {sha(r / 'summary.json')} -->", ""]
    return "\n".join(parts)


def outputs(root: Path) -> dict[Path, str]:
    # Technische Prüf-Logs und archivierte Projektstände werden nicht als aktuelle
    # Berichte aufbereitet. Historische Vorabpläne behalten ihren damaligen Inhalt.
    result = {}
    for source in sorted((root / "docs").rglob("*.txt")):
        relative = source.relative_to(root)
        if "archive" not in relative.parts or "project-history" in relative.parts:
            result[relative.with_suffix(".md")] = historical_markdown(source)
    result[PILOT / "results/BERICHT.md"] = pilot_report(root)
    result[PILOT / "results/ERKENNTNISSE.md"] = pilot_insights(root)
    return result


def pilot_insights(root: Path) -> str:
    r = root / PILOT / "results"
    s = pilot_summary(root)
    models = s["primary_all_50_questions"]
    small = models["qwen-30b-instruct"]
    pair = small["paired_language_differences"]["translation_de"]
    rows = []
    for model, name in MODELS.items():
        cells = models[model]["conditions"].values()
        n = sum(c["paired_answer_confidence_n"] for c in cells)
        frequent = sum(c["confidence_frequencies"].get("95", 0) for c in models[model]["conditions"].values())
        rows.append([name, f"{frequent}/{n}", fmt(100 * frequent / n, 1) + " %"])
    return "\n".join([
        "# Erkenntnisse und nächste Entscheidungen", "", "Stand: **7. Dezember 2026**, nach Abschluss des explorativen methodischen Piloten.", "",
        "## Was der Pilot erfolgreich gezeigt hat", "",
        "Die technische Durchführung ist möglich: 1.500 geplante Anfragen sind protokolliert, 1.498 Modellantworten liegen vor. "
        "Alle erhaltenen Antworten erfüllten das verlangte Format. Zwei Anbieterfehler blieben dokumentierte fehlende Messungen; sie wurden weder wiederholt noch ersetzt.", "",
        f"Bekannte Kosten laut API: **{s['cost_usd_exact'].replace('.', ',')} USD**. Für zwei Fehlanfragen fehlen Kostenangaben; "
        "die separate Reserve von 0,001256 USD ist keine gemessene Gebühr. Der Kostenrahmen betrug 1 USD.", "",
        "## Antwortgenauigkeit und Konfidenz hängen nicht automatisch zusammen", "",
        "Beim kleineren Modell sinkt die Genauigkeit von 93,33 % im Original auf 88,00 % in der deutschen Übersetzung. "
        f"Die gepaarte Differenz beträgt **{fmt(pair['mean_accuracy_difference_pp'], signed=True)} Prozentpunkte bei {pair['paired_accuracy_n']} Fragen**. "
        f"Sie konzentriert sich auf {pair['accuracy_lower_n']} Ursprungsfragen; die zusätzlichen falschen Einzelantworten sind keine unabhängigen neuen Aufgaben. "
        "Die mittlere Konfidenz bleibt nahezu unverändert: 95,18 gegenüber 95,12. Die drei betroffenen deutschen Varianten sind noch nicht vollständig manuell geprüft; die Ursache ist offen.", "",
        md_table(["Modell", "Konfidenz genau 95", "Anteil"], rows, (2,)),
        "Qwen3 30B nennt sonst ausschließlich 98. Alle 48 nach ARC-Referenz falschen Antworten in den vier Konfidenzbedingungen "
        "erhalten ebenfalls 95. Qwen3 235B streut zwischen 85 und 100 und nennt bei falschen Antworten im Mittel niedrigere Werte als bei richtigen. "
        "Die Häufungen sind beobachtet; ihre Ursache wurde nicht bestimmt. Die Systemanweisung enthält keinen Beispielwert 95.", "",
        "**Kalibrierung** fragt, ob beispielsweise mit 95 angegebene Antworten ungefähr zu 95 % richtig sind. "
        "**Trennschärfe** fragt, ob falsche Antworten niedrigere Konfidenz erhalten als richtige. Eine fast konstante Angabe kann im Mittel passen "
        "und trotzdem kaum bei der Erkennung einzelner Fehler helfen. Konfidenz ist eine Selbstauskunft, keine direkte Messung interner Modellwahrscheinlichkeiten.", "",
        "## Warum die offenen Quellfragen wichtig sind", "",
        "Über alle Abfragemodi betreffen beim kleineren Modell 30 von 57 und beim größeren 29 von 42 offiziell falschen Antworten "
        "die drei bereits vor diesem Lauf markierten Quellen. Die primäre Auswertung behält alle 50 Fragen und unveränderte offizielle Referenzlabels. "
        "Die ergänzende 47-Fragen-Betrachtung ist keine bereinigte Ersatzanalyse und bestätigt keine alternativen Goldlabels.", "",
        "Ohne diese drei Quellen verbleiben besonders beim größeren Modell sehr wenige Fehler. Das begrenzt die Aussagekraft von "
        "Konfidenzvergleichen und AUROC. Hohe Genauigkeit allein garantiert daher keine geeignete Datenbasis für die Untersuchung von Fehlkonfidenz.", "",
        "## Was sich noch nicht belastbar ableiten lässt", "",
        "- Keine bestätigten allgemeinen Spracheffekte, keine Modellrangfolge und keine Übertragung auf alle Sprachmodelle oder Fachgebiete.\n"
        "- Nur 50 Ursprungsfragen und zwei Modelle derselben Familie. Drei Wiederholungen sind keine drei unabhängigen Fragen.\n"
        "- Zwölf erzeugte Varianten manuell geprüft, 138 nicht vollständig inhaltlich geprüft; Bedeutungsänderungen können scheinbare Spracheffekte verursachen.\n"
        "- Keine Signifikanztests. Wenige Fehler und offene Referenzen begrenzen die Konfidenzdiagnostik.\n"
        "- Der Seed reproduziert den Anfrageplan, nicht bitidentische spätere API-Antworten.", "",
        "## Nächste Schritte", "",
        "1. Die drei offenen ARC-Quellfragen fachlich klären und eine einheitliche Regel für strittige Referenzen vor der Hauptstudie festlegen.\n"
        "2. Auffällige Varianten gezielt und zusätzlich eine unabhängig ausgewählte Stichprobe auf Bedeutungserhalt prüfen. "
        "Änderungen als neue Datenversion dokumentieren; aktuelle Rohantworten und Ergebnisse unverändert erhalten.\n"
        "3. Modellumfang, Zahl unabhängiger Fragen, Materialkontrolle und Analyseplan anhand der Pilotgrenzen abstimmen. "
        "Der ARC-Testsplit wurde in diesem Pilot nicht verwendet.\n"
        "4. Die Pilotbefunde im Paper getrennt von der Hauptstudie als Begründung methodischer Entscheidungen dokumentieren. "
        "Die automatische KI-Qualitätsprüfung bleibt vorerst zurückgestellt; es wurde keine Anfrage an GPT-4.1 mini gesendet.", "",
        "## Daten und Nachweise", "",
        "- [Ergebnistabellen einschließlich Kontrollen, gepaarter Vergleiche und Sensitivität](BERICHT.md)\n"
        "- [Vollständige Kennzahlen](summary.json) und [unveränderte ursprüngliche Einordnung](ERKENNTNISSE.txt)\n"
        "- [Gezielte Prüfliste](PRUEFHINWEISE_NACH_PILOT.md) und [aktueller Arbeitsplan](../../../NEXT_STEPS.md)", "",
        f"<!-- summary.json SHA256: {sha(r / 'summary.json')} -->", "",
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Nur prüfen, ob alle Lesefassungen aktuell sind")
    args = parser.parse_args()
    stale = []
    generated = outputs(ROOT)
    for relative, content in generated.items():
        path = ROOT / relative
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            stale.append(str(relative))
            if not args.check:
                path.write_text(content, encoding="utf-8")
    if args.check and stale:
        raise SystemExit("Markdown-Lesefassungen fehlen oder weichen ab:\n" + "\n".join(stale))
    print(f"{len(generated)} Markdown-Lesefassungen " + ("geprüft; alle aktuell." if args.check else f"verarbeitet; {len(stale)} aktualisiert."))


if __name__ == "__main__":
    main()
