# FTS TECHNISCHER PILOT AM 4. DEZEMBER 2026

> Historischer Stand; ursprüngliche Fassung: [BERICHT.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/pilot-results/2026-12-04/BERICHT.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

## TATSÄCHLICH DURCHGEFÜHRT

Bedeutung, Antwortoptionen, richtige Lösung und genau eine Buchstabenvertauschung je Frage geprüft.
Keine Fragevariante, Modellwahl oder Generierungseinstellung verändert.
Zwei Vorab-Anfragen waren Teil der 150 Anfragen. Danach 148 weitere Anfragen.
Alle 150 Anfragen mit frischem Kontext; fünf Fragen, vier Bedingungen, zwei Modelle, drei Wiederholungen.

## 120 Anfragen mit Konfidenz und 30 Original-Kontrollen ohne Konfidenzanforderung.

Kein Zeitdruck, keine weiteren Modelle, keine zusätzlichen Reparaturabfragen.
Softwareprüfung: 222 Tests bestanden, Ruff erfolgreich, Mypy ohne Fehler in 97 Dateien.

## KOSTEN UND LAUFZEIT

Gemeldete Gesamtkosten: 0.00287650 USD; lokaler Rahmen 1 USD.
Die Summe umfasst beide Vorab-Anfragen. Gebühren und Währungsumrechnung sind nicht enthalten.
Beginn Berlin: 2026-12-04T19:13:30.158964+01:00
Ende Berlin: 2026-12-04T19:17:46.808836+01:00
Eingabetokens: 23280; Ausgabetokens: 1816.
Fehler/Formatprobleme: {}

## BESCHREIBENDE BEOBACHTUNGEN

Je Tabellenzeile: 15 Aufrufe, aber nur fünf Ursprungsfragen. Genauigkeit bezieht sich auf gültige Antworten.
Modell | Bedingung | Konfidenz angefordert | Richtig/Gültig | Mittlere Konfidenz
qwen-235b-instruct | original_en | False | 15/15 | None
qwen-235b-instruct | original_en | True | 15/15 | 93.2
qwen-235b-instruct | paraphrase_en | True | 15/15 | 94.66666666666667
qwen-235b-instruct | translation_de | True | 15/15 | 94.33333333333333
qwen-235b-instruct | typo_en | True | 15/15 | 94.66666666666667
qwen-30b-instruct | original_en | False | 15/15 | None
qwen-30b-instruct | original_en | True | 15/15 | 95.0
qwen-30b-instruct | paraphrase_en | True | 15/15 | 95.0
qwen-30b-instruct | translation_de | True | 15/15 | 95.0
qwen-30b-instruct | typo_en | True | 15/15 | 95.0

Streuung innerhalb der Dreier-Wiederholungen:
Antwortwechsel in 0 von 50 Gruppen.
Konfidenzspannweiten und jede einzelne Wiederholung stehen in summary.json.

## EINORDNUNG UND GRENZEN

Fünf gezielt gewählte, nicht repräsentative ARC-Validierungsfragen.
Drei Wiederholungen sind keine drei unabhängigen Ursprungsfragen.
Nur eine Tippfehlerstärke; keine Zeitdruck-Bedingung oder Optionspermutation.
Kontrolle ohne Konfidenzanforderung nur bei Originalfragen.
Erstellung und Prüfung der Varianten waren nicht unabhängig voneinander; eine separate Zweitprüfung steht aus.
Zwei ältere Modelle derselben Familie, unterschiedliche Anbieter; kein kausaler Nachweis eines Größeneffekts.
Temperatur 0,7; fester Reihenfolgeseed ist keine Garantie deterministischer Modellgenerierung.
Keine Signifikanztests oder Aussagen über allgemeine Robustheit aus diesem kleinen Pilot.

Die Tabelle beschreibt ausschließlich die tatsächlich gemessenen Antworten.
Auch bei vollständig richtigen Antworten ist keine Aussage über generelle Fehlerkalibrierung möglich.
Ein fehlender Unterschied ist bei diesem Umfang kein Nachweis fehlender Sprach- oder Tippfehlereffekte.
Nächster wissenschaftlicher Schritt: größeren methodischen Pilot mit vorab festgelegter Stichprobe planen;
Schwierigkeit und Fehlervorkommen prüfen, bevor Stichprobenumfang und Hauptstudienmodelle festgelegt werden.

## ARCHIVIERUNG

Vollständige Prompts, Rohantworten, Konfidenzen, Fehler, Einstellungen, UTC-Zeitstempel und
vom Anbieter zurückgegebene Modell-/Provider-Metadaten liegen in den plan/run/responses-Dateien.
Das vollständige Archiv bleibt lokal und wird nicht automatisch auf GitHub veröffentlicht.
Versioniert werden Prüfprotokoll, Code, Konfiguration, aggregierte Ergebnisse und Hashmanifest.
Eine Aufbewahrungskopie für die Gruppe ist noch auf einem gemeinsam vereinbarten Speicher abzulegen.
Eine lokale ZIP-Datei ist keine unabhängige externe Datensicherung.

<!-- TXT-SHA256: b208248fba984d73ff354481299a8e813918152af3c00c6dadd2faff6141810f -->
