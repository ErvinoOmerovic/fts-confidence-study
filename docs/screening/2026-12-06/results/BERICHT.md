# ORIGINALFRAGEN-VORTEST AM 6. DEZEMBER 2026

> Historischer Stand; ursprüngliche Fassung: [BERICHT.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/screening/2026-12-06/results/BERICHT.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

## PLAN UND ZEITLICHE NACHVOLLZIEHBARKEIT

Auswahl und Auswertungsplan vor Modellanfragen in Git festgehalten.

## 50 Zufallsfragen ohne Zurücklegen aus 294 ungenutzten Validierungsfragen.

Keine Auswahl nach Modellantworten, Schwierigkeit oder Optionszahl.
Nur englische Originalfragen mit Konfidenz; zwei Modelle, drei Aufrufe: 300 Anfragen.
Modellkennungen, Prompt und Einstellungen gegenüber Technikpilot unverändert.
Beginn UTC: 2026-12-06T12:20:29.812660+00:00; Ende UTC: 2026-12-06T12:27:28.588605+00:00.
Ausführungscode-Commit: 081386eecef20521ec2586bb45d33341dbc84ec5
Kosten laut API: 0.00601487 USD; Rahmen 1 USD, Gebühren/Umrechnung nicht enthalten.

## GEMESSENE ERGEBNISSE

## Qwen3 235B

Richtig: 142/150 gültige Antworten; falsch: 8; ungültig: 0.
Genauigkeit: 94.66666666666667 %; Konfidenzmittel: 93.25342465753425.
Konfidenz bei richtigen Antworten: 93.39285714285714; bei falschen: 90.0.
Konfidenzverteilung: {85: 26, 90: 12, 95: 95, 100: 13}
Paare mit gültiger Antwort und Konfidenz: 146; fehlende Konfidenz bei richtigen/falschen Antworten: 2/2.
Beschreibende Antwort-AUROC: 0.6696428571428571; binärer Brier-Score: 0.039332191780821917.
Mittlere Konfidenz minus Genauigkeit: -2.636986301369863 Prozentpunkte.
Fragen mit Antwortwechsel: 1/50; mit Konfidenzwechsel: 11/50.
Immer richtig über drei Aufrufe: 47; immer falsch: 2.
Fehler-/Formatmarkierungen: {'response_keys': 4, 'confidence': 4}

## Qwen3 30B

Richtig: 139/150 gültige Antworten; falsch: 11; ungültig: 0.
Genauigkeit: 92.66666666666667 %; Konfidenzmittel: 95.16.
Konfidenz bei richtigen Antworten: 95.1726618705036; bei falschen: 95.0.
Konfidenzverteilung: {95: 142, 98: 8}
Paare mit gültiger Antwort und Konfidenz: 150; fehlende Konfidenz bei richtigen/falschen Antworten: 0/0.
Beschreibende Antwort-AUROC: 0.5287769784172662; binärer Brier-Score: 0.068388.
Mittlere Konfidenz minus Genauigkeit: 2.493333333333333 Prozentpunkte.
Fragen mit Antwortwechsel: 1/50; mit Konfidenzwechsel: 4/50.
Immer richtig über drei Aufrufe: 46; immer falsch: 3.
Fehler-/Formatmarkierungen: {}

## METHODISCHE GRENZEN

n=50 Ursprungsfragen; 150 Aufrufe je Modell sind keine 150 unabhängigen Fragen.
Die Auswertung ist explorativ und nicht die Hauptstudie. Keine Sprachbedingungen verglichen.
AUROC ist bei nur einer Korrektheitsklasse nicht definiert (null).
Der binäre Brier-Score bezieht sich auf die Korrektheit der gewählten Antwort, nicht die gesamte Optionsverteilung.
Mittlere Konfidenz ist eine Selbstauskunft, keine direkte Messung interner Unsicherheit.
Zufallsauswahl und Anfrageplan sind reproduzierbar; stochastische API-Antworten und spätere Anbieterstände sind nicht bitidentisch garantiert.
Keine kausale Modellgrößenaussage: Training und Anbieter unterscheiden sich ebenfalls.
Weitere Studienentscheidungen dürfen nicht zu nachträglichem Herausfiltern unerwünschter Antworten führen.
Vor dem Sprachvergleich sind Bedeutungserhalt, Stichprobenplan und Hauptstudienmodelle separat festzulegen.

## DATEIEN

selection.json: gezogene IDs, ausgeschlossene Fragen, Seeds und Python-Version.
plan.json und VORABPLAN.txt: vorab festgehaltener vollständiger Plan und Auswertung.
Lokaler Laufordner: vollständige Prompts, Rohantworten, Token, Kosten, Metadaten und UTC-Zeitstempel.
summary.json: alle Gruppen und Werte jeder einzelnen Wiederholung.
Ein zusätzliches ZIP-Archiv mit Rohdaten und Eingaben wird mit SHA256 verifiziert.
Die lokale ZIP-Kopie ersetzt keine unabhängige gemeinsame Datensicherung.

<!-- TXT-SHA256: 376f26ba9acf35e2ec4ae1729a50171557b6f20f48f31a7cd12a4d44de7815c4 -->
