# Explorativer methodischer Pilot vom 7. Dezember 2026

Der Lauf ist abgeschlossen: **1.500 Anfragen protokolliert, 1.498 Modellantworten erhalten, zwei Antworten nach Anbieterfehlern fehlend.** Alle erhaltenen Antworten erfüllten das verlangte Format. Die Ergebnisse sind explorativ; die Hauptstudie wurde noch nicht durchgeführt.

[Einordnung und nächste Entscheidungen](ERKENNTNISSE.md) · [Vollständige Kennzahlen](summary.json) · [Reproduktion](../REPRODUKTION.md)

## Durchführung und Kosten

| Merkmal | Dokumentierter Wert |
| --- | --- |
| Ursprungsfragen | 50 |
| Anfragen mit Konfidenz / ohne Konfidenz | 1200 / 300 |
| Erhaltene / fehlende Antworten | 1498 / 2 |
| Bekannte Kosten laut API | 0,02930105 USD |
| Reserve für Fehlanfragen ohne Kostenangabe | 0,001256 USD; keine gemessene Gebühr |
| Vorgesehener Kostenrahmen | 1 USD |
| Eingabe- / Ausgabetoken laut API | 238410 / 18208 |

Anfrage 249 endete mit HTTP 502, Anfrage 847 mit einer Zeitüberschreitung. Nach dokumentierter Freigabe wurden jeweils nur unversuchte Anfragen fortgesetzt. Keine Fehlanfrage wurde wiederholt; keine fehlende Antwort wurde ersetzt oder als fachlich falsch gezählt. Anbieter und Modell blieben wie geplant.

Durchführung: 07.12.2026, 09:47:32 bis 10:33:17 Uhr (Europe/Berlin; UTC+1).

## Datenbasis und Aussagebereich

50 zufällig ausgewählte ARC-Challenge-Validierungsfragen, vier Sprachbedingungen, zwei Modelle und drei Wiederholungen. Zusätzliche Kontrollen verwenden nur das englische Original ohne Konfidenzanforderung. Die offizielle ARC-Referenz und alle Ursprungsfragen bleiben unverändert.

**Zwölf von 150 erzeugten Varianten sind manuell geprüft; 138 sind nicht vollständig inhaltlich geprüft.** Die Kennzeichnung richtig/falsch bezieht sich auf das offizielle ARC-Label. 150 Aufrufe je Zelle entsprechen 50 Ursprungsfragen mit drei verschachtelten Wiederholungen, nicht 150 unabhängigen Fragen.

## Primäre Ergebnisse: alle 50 Fragen

### Qwen3 30B

| Bedingung | Richtig / gültig | Fehlend | Genauigkeit | Ø Konfidenz | Ø bei richtig | Ø bei falsch |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Original EN | 140/150 | 0 | 93,33 % | 95,18 | 95,19 | 95,00 |
| Übersetzung DE | 132/150 | 0 | 88,00 % | 95,12 | 95,14 | 95,00 |
| Umformulierung EN | 141/150 | 0 | 94,00 % | 95,16 | 95,17 | 95,00 |
| Tippfehler EN | 138/149 | 1 | 92,62 % | 95,22 | 95,24 | 95,00 |

| Bedingung | AUROC | Brier | Fragen mit Antwortwechsel | Fragen mit Konfidenzwechsel | Konfidenzverteilung (Wert: Anzahl) |
| --- | ---: | ---: | ---: | ---: | --- |
| Original EN | 0,532 | 0,0624 | 1 | 4 | 95: 141; 98: 9 |
| Übersetzung DE | 0,523 | 0,1104 | 0 | 5 | 95: 144; 98: 6 |
| Umformulierung EN | 0,528 | 0,0564 | 0 | 6 | 95: 142; 98: 8 |
| Tippfehler EN | 0,540 | 0,0688 | 1 | 4 | 95: 138; 98: 11 |

### Qwen3 235B

| Bedingung | Richtig / gültig | Fehlend | Genauigkeit | Ø Konfidenz | Ø bei richtig | Ø bei falsch |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Original EN | 143/150 | 0 | 95,33 % | 93,72 | 93,94 | 89,29 |
| Übersetzung DE | 142/150 | 0 | 94,67 % | 93,60 | 93,98 | 86,88 |
| Umformulierung EN | 141/150 | 0 | 94,00 % | 93,43 | 93,65 | 90,00 |
| Tippfehler EN | 142/150 | 0 | 94,67 % | 93,37 | 93,56 | 90,00 |

| Bedingung | AUROC | Brier | Fragen mit Antwortwechsel | Fragen mit Konfidenzwechsel | Konfidenzverteilung (Wert: Anzahl) |
| --- | ---: | ---: | ---: | ---: | --- |
| Original EN | 0,731 | 0,0425 | 1 | 16 | 85: 24; 90: 8; 95: 100; 98: 1; 100: 17 |
| Übersetzung DE | 0,864 | 0,0454 | 2 | 13 | 85: 24; 90: 13; 95: 94; 100: 19 |
| Umformulierung EN | 0,696 | 0,0544 | 4 | 9 | 85: 28; 90: 9; 95: 95; 100: 18 |
| Tippfehler EN | 0,678 | 0,0489 | 2 | 12 | 85: 26; 90: 10; 95: 101; 100: 13 |

Die Konfidenzskala reicht von 0 bis 100. AUROC beschreibt die Trennung richtiger und falscher Antworten durch die Konfidenz (0,5: keine Trennung; 1: vollständige Trennung). Der binäre Brier-Score verwendet die auf 0 bis 1 umgerechnete Konfidenz für die Korrektheit der gewählten Antwort, keine vollständige Verteilung über alle Optionen. Kleinere Brier-Werte sind günstiger. Beide Kennzahlen sind hier nur beschreibend auf Antwortebene.

## Gepaarte Vergleiche zur Originalbedingung

Zuerst werden die drei gültigen Wiederholungen je Ursprungsfrage gemittelt. Nur vollständige Dreiergruppen auf beiden Seiten werden verglichen. Eine Differenz ist **Variante minus Original**. Bei fehlenden Messungen sinkt die Zahl vollständiger Fragepaare.

| Modell | Variante | Δ Genauigkeit (Prozentpunkte) | Δ Konfidenz (Punkte) | Fragepaare |
| --- | --- | ---: | ---: | ---: |
| Qwen3 30B | Übersetzung DE | -5,33 | -0,06 | 50 |
| Qwen3 30B | Umformulierung EN | +0,67 | -0,02 | 50 |
| Qwen3 30B | Tippfehler EN | -0,68 | +0,04 | 49 |
| Qwen3 235B | Übersetzung DE | -0,67 | -0,12 | 50 |
| Qwen3 235B | Umformulierung EN | -1,33 | -0,29 | 50 |
| Qwen3 235B | Tippfehler EN | -0,67 | -0,35 | 50 |

## Originalkontrolle ohne Konfidenz

| Modell | Richtig / gültig | Fehlend | Mit minus ohne Konfidenz (Prozentpunkte) | Fragepaare |
| --- | --- | ---: | ---: | ---: |
| Qwen3 30B | 140/149 | 1 | -0,68 | 49 |
| Qwen3 235B | 140/150 | 0 | +2,00 | 50 |

Das fehlende Konfidenzfeld der Kontrolle ist beabsichtigt und kein Formatfehler. Die Kontrollunterschiede sind keine bestätigten allgemeinen Effekte der Konfidenzanforderung.

## Ergänzende Sensitivitätsbetrachtung: 47 Fragen

Hier werden ausschließlich die drei bereits vor diesem Lauf markierten Quellen ausgenommen: `Mercury_7171938` (Frage 3), `Mercury_7044100` (20) und `Mercury_7144795` (35). Diese Betrachtung ersetzt die primäre Beschreibung mit allen 50 Fragen nicht und bestätigt keine alternativen Referenzlabels. Die Markierungen entstanden bei bereits bekannten früheren Screeningdaten; es besteht keine externe Präregistrierung.

| Modell | Bedingung | Richtig / gültig | Genauigkeit | Ø Konfidenz | Falsche Antworten |
| --- | --- | --- | ---: | ---: | ---: |
| Qwen3 30B | Original EN | 137/141 | 97,16 % | 95,19 | 4 |
| Qwen3 30B | Übersetzung DE | 129/141 | 91,49 % | 95,13 | 12 |
| Qwen3 30B | Umformulierung EN | 138/141 | 97,87 % | 95,17 | 3 |
| Qwen3 30B | Tippfehler EN | 135/140 | 96,43 % | 95,24 | 5 |
| Qwen3 235B | Original EN | 140/141 | 99,29 % | 93,89 | 1 |
| Qwen3 235B | Übersetzung DE | 139/141 | 98,58 % | 94,01 | 2 |
| Qwen3 235B | Umformulierung EN | 138/141 | 97,87 % | 93,55 | 3 |
| Qwen3 235B | Tippfehler EN | 139/141 | 98,58 % | 93,58 | 2 |

## Grenzen

- Nur 50 Ursprungsfragen und zwei Modelle derselben Qwen-Familie; keine allgemeine Modellrangfolge oder Übertragung auf alle Fachgebiete.
- Unvollständig geprüfte Varianten und mehrdeutige Originalfragen können beobachtete Unterschiede mitverursachen.
- Wenige falsche Antworten begrenzen Konfidenzdiagnostik und AUROC. Ohne beide Antwortklassen wäre AUROC nicht definiert.
- Keine Signifikanztests oder bestätigten kausalen Spracheffekte. Wiederholungen derselben Frage sind abhängig.
- Frühere Screeningantworten wurden nicht als aktuelle Originalbedingung übernommen. Ein kausaler Effekt des JSON-Schemas wurde nicht untersucht.
- Reihenfolge und Auswertung sind nachvollziehbar; spätere stochastische API-Antworten sind nicht bitidentisch garantiert.

## Nachweise

- [Archivierter Originalbericht](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/exploratory-pilot/2026-12-07/results/BERICHT.txt) und [vollständige Auswertung](summary.json)
- [Alle Einzelversuche](EINZELERGEBNISSE.tsv) und [Fragegruppen](FRAGEGRUPPEN.json)
- [Vorabplan](../VORABPLAN.md), [Chronologie](../CHRONOLOGIE.json) und [Endstatus](../STATUS_FINAL.json)
- [Gezielte Prüfliste nach dem Lauf](PRUEFHINWEISE_NACH_PILOT.md)
- [Nachweis der Offline-Reproduktion](REPRODUKTIONSPRUEFUNG.json)

<!-- summary.json SHA256: a38c267d74f32c4614f5028ce9c9d16ac9d4be1d1c45cfaf65be6875199c75ff -->
