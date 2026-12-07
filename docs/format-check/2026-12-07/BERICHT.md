# LIVE-FORMATCHECK – 7. DEZEMBER 2026

> Historischer Stand; ursprüngliche Fassung: [BERICHT.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/format-check/2026-12-07/BERICHT.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

## Ergebnis

Acht von acht geplanten Anfragen wurden erfolgreich abgeschlossen. Keine
Anbieterfehler, keine Formatfehler, keine abgeschnittenen Antworten und keine
Reparaturabfragen. Beide Modelle wurden bei drei und vier Antwortoptionen mit
und ohne Konfidenzanforderung geprüft. Alle Kombinationen sind vorhanden.
Alle acht Antworten waren zusätzlich richtig; das ist hier ein Nebenbefund.

Qwen3 30B A3B Instruct 2507 / angeforderte Route SiliconFlow/fp8
Vier Antworten im gültigen Format, zwei gültige Konfidenzen: 95 und 98.
Zwei Kontrollantworten nur mit answer, ohne confidence.
Anbieter-Metadaten melden SiliconFlow und die angeforderte Modellkennung.

## 554 Eingabetokens, 38 Ausgabetokens; API-Kosten 0,00006126 USD.

Qwen3 235B A22B 2507 / angeforderte Route DeepInfra/fp8
Vier Antworten im gültigen Format, zwei gültige Konfidenzen: 100 und 95.
Zwei Kontrollantworten nur mit answer, ohne confidence.
Anbieter-Metadaten melden DeepInfra und die angeforderte Modellkennung.

## 554 Eingabetokens, 43 Ausgabetokens; API-Kosten 0,00007351 USD.

## Kosten

Gemeldete Gesamtkosten: 0,00013477 USD, entsprechend 0,013477 US-Cent.
Der Rahmen von 0,01 USD (einem US-Cent) wurde eingehalten. Kosten beziehen sich
auf diese acht API-Antworten; Gebühren und Wechselkurse sind nicht berücksichtigt.
1.108 Eingabetokens und 81 Ausgabetokens, zusammen 1.189 Tokens laut API.
Keine Anfrage an GPT-4.1 mini oder andere Qualitätsprüfmodelle ausgeführt.

## Was daraus folgt

Die aktuelle Integration mit response_format/json_schema wurde für diese acht
konkreten Anfragen an beiden festgelegten Anbietern erfolgreich geprüft. Die
Anfragen wurden angenommen und die Antworten entsprachen dem verlangten Schema.
Die lokale Verarbeitung liest gültige Optionsnummern und numerische Konfidenzen,
erhält 100 als zulässigen Randwert und verlangt bei Kontrollen keine Konfidenz.
Alle Anbieterabschlüsse melden stop; Kosten und Metadaten liegen vor.

## Was offen bleibt

Zwei Fragen und eine Wiederholung je Kombination erlauben keine Aussage über
allgemeine Modellleistung, Kalibrierung, Sprachrobustheit oder Häufigkeit von
Formatfehlern in einem größeren Lauf. Beide Quelllösungen sind Option 1; andere
korrekte Antwortpositionen wurden hier nicht empirisch geprüft. Der lokale
Parser und seine Grenzen sind zusätzlich durch Softwaretests abgedeckt.
Das Fehlen ungültiger Felder in acht Antworten beweist weder universelle
Schemaerzwingung noch eine Verbesserung gegenüber dem alten freien JSON-Format.
Es gibt keinen randomisierten Vergleich der beiden Ausgabeprotokolle.
Die Werte 95, 98 und 100 sind keine nachgewiesene Kalibrierungsverbesserung.
Vorherige Daten bleiben unverändert und werden nicht als neue Ausgangsbedingung
mit diesem Schema vermischt. Die englischen Originale sind deshalb auch im
späteren Vier-Bedingungen-Pilot erneut vorgesehen.

## Stand des größeren Piloten

Die technische Vorbedingung dieses kleinen Formatchecks ist erfüllt. Die

## 50 Fragegruppen mit insgesamt 150 synthetischen Varianten sind weiterhin pending.

Die zwölf bereits handbewerteten echten Varianten decken nicht alle Varianten ab.
Die Bedeutungskontrolle/Freigabe muss abgeschlossen und für Quellfragen 3, 20 und
35 eine dokumentierte fachliche Entscheidung getroffen werden. Quelllabels,
Auswahl und synthetische Varianten wurden in diesem Schritt nicht geändert.
Erst danach den getrennten 1.500-Anfragen-Piloten beauftragen. Dieser wurde
nicht gestartet. Die KI-Qualitätsprüfung bleibt wie gewünscht zurückgestellt.

## Nachvollziehbarkeit

Vorabplan, Anbieter-Snapshot, genehmigte separate Originaldatendatei und vollständiger
Anfrageplan sind vor der ersten Anfrage gespeichert. Laufdateien enthalten jeden
System-/Benutzerprompt, das JSON-Schema, rohe Antworten mit Metadaten, extrahierte
Werte, Modellkennung, Route, Einstellungen, Token, Kosten, Zeitstempel und Fehler.
Der Quellstand vor der Ausführung wurde als separates ZIP mit Prüfsummen gesichert;
der Git-Commit allein enthält die noch uncommitteten lokalen Änderungen nicht.
Ein Gesamtarchiv enthält zusätzlich Rohdaten und Auswertung. Zugangsdaten sind
ausgeschlossen. Kein Commit und kein Push durchgeführt.

## Reproduktion im PyCharm-Terminal, Arbeitsordner backend

Kostenlose Vorschau:

```bash
uv run python -m src.fts_pilot --data data/fts_format_check_20261207/questions.json --config config/fts_format_check_20261207.toml --output output/fts_format_check_review_2026-12-07
```

Dieser Befehl sendet keine Anfrage. Ein erneuter Live-Lauf verursacht zusätzliche
Kosten und ist nicht Teil dieser Freigabe. Dafür neuen Auftrag, datierte Fassung
und frischen Ausgabeordner verwenden. Bei gleicher Reihenfolge und Einstellungen
sind stochastische API-Antworten und spätere Anbieterstände nicht garantiert identisch.

<!-- TXT-SHA256: fd848df12d546783bbef23648ce05a6bcb40a484d766e70f5e710e7e5ffe25c9 -->
