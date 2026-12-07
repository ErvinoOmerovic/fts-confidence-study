# Erkenntnisse und nächste Entscheidungen

Stand: **7. Dezember 2026**, nach Abschluss des explorativen methodischen Piloten.

## Was der Pilot erfolgreich gezeigt hat

Die technische Durchführung ist möglich: 1.500 geplante Anfragen sind protokolliert, 1.498 Modellantworten liegen vor. Alle erhaltenen Antworten erfüllten das verlangte Format. Zwei Anbieterfehler blieben dokumentierte fehlende Messungen; sie wurden weder wiederholt noch ersetzt.

Bekannte Kosten laut API: **0,02930105 USD**. Für zwei Fehlanfragen fehlen Kostenangaben; die separate Reserve von 0,001256 USD ist keine gemessene Gebühr. Der Kostenrahmen betrug 1 USD.

## Antwortgenauigkeit und Konfidenz hängen nicht automatisch zusammen

Beim kleineren Modell sinkt die Genauigkeit von 93,33 % im Original auf 88,00 % in der deutschen Übersetzung. Die gepaarte Differenz beträgt **-5,33 Prozentpunkte bei 50 Fragen**. Sie konzentriert sich auf 3 Ursprungsfragen; die zusätzlichen falschen Einzelantworten sind keine unabhängigen neuen Aufgaben. Die mittlere Konfidenz bleibt nahezu unverändert: 95,18 gegenüber 95,12. Die drei betroffenen deutschen Varianten sind noch nicht vollständig manuell geprüft; die Ursache ist offen.

| Modell | Konfidenz genau 95 | Anteil |
| --- | --- | ---: |
| Qwen3 30B | 565/599 | 94,3 % |
| Qwen3 235B | 390/600 | 65,0 % |

Qwen3 30B nennt sonst ausschließlich 98. Alle 48 nach ARC-Referenz falschen Antworten in den vier Konfidenzbedingungen erhalten ebenfalls 95. Qwen3 235B streut zwischen 85 und 100 und nennt bei falschen Antworten im Mittel niedrigere Werte als bei richtigen. Die Häufungen sind beobachtet; ihre Ursache wurde nicht bestimmt. Die Systemanweisung enthält keinen Beispielwert 95.

**Kalibrierung** fragt, ob beispielsweise mit 95 angegebene Antworten ungefähr zu 95 % richtig sind. **Trennschärfe** fragt, ob falsche Antworten niedrigere Konfidenz erhalten als richtige. Eine fast konstante Angabe kann im Mittel passen und trotzdem kaum bei der Erkennung einzelner Fehler helfen. Konfidenz ist eine Selbstauskunft, keine direkte Messung interner Modellwahrscheinlichkeiten.

## Warum die offenen Quellfragen wichtig sind

Über alle Abfragemodi betreffen beim kleineren Modell 30 von 57 und beim größeren 29 von 42 offiziell falschen Antworten die drei bereits vor diesem Lauf markierten Quellen. Die primäre Auswertung behält alle 50 Fragen und unveränderte offizielle Referenzlabels. Die ergänzende 47-Fragen-Betrachtung ist keine bereinigte Ersatzanalyse und bestätigt keine alternativen Goldlabels.

Ohne diese drei Quellen verbleiben besonders beim größeren Modell sehr wenige Fehler. Das begrenzt die Aussagekraft von Konfidenzvergleichen und AUROC. Hohe Genauigkeit allein garantiert daher keine geeignete Datenbasis für die Untersuchung von Fehlkonfidenz.

## Was sich noch nicht belastbar ableiten lässt

- Keine bestätigten allgemeinen Spracheffekte, keine Modellrangfolge und keine Übertragung auf alle Sprachmodelle oder Fachgebiete.
- Nur 50 Ursprungsfragen und zwei Modelle derselben Familie. Drei Wiederholungen sind keine drei unabhängigen Fragen.
- Zwölf erzeugte Varianten manuell geprüft, 138 nicht vollständig inhaltlich geprüft; Bedeutungsänderungen können scheinbare Spracheffekte verursachen.
- Keine Signifikanztests. Wenige Fehler und offene Referenzen begrenzen die Konfidenzdiagnostik.
- Der Seed reproduziert den Anfrageplan, nicht bitidentische spätere API-Antworten.

## Nächste Schritte

1. Die drei offenen ARC-Quellfragen fachlich klären und eine einheitliche Regel für strittige Referenzen vor der Hauptstudie festlegen.
2. Auffällige Varianten gezielt und zusätzlich eine unabhängig ausgewählte Stichprobe auf Bedeutungserhalt prüfen. Änderungen als neue Datenversion dokumentieren; aktuelle Rohantworten und Ergebnisse unverändert erhalten.
3. Modellumfang, Zahl unabhängiger Fragen, Materialkontrolle und Analyseplan anhand der Pilotgrenzen abstimmen. Der ARC-Testsplit wurde in diesem Pilot nicht verwendet.
4. Die Pilotbefunde im Paper getrennt von der Hauptstudie als Begründung methodischer Entscheidungen dokumentieren. Die automatische KI-Qualitätsprüfung bleibt vorerst zurückgestellt; es wurde keine Anfrage an GPT-4.1 mini gesendet.

## Daten und Nachweise

- [Ergebnistabellen einschließlich Kontrollen, gepaarter Vergleiche und Sensitivität](BERICHT.md)
- [Vollständige Kennzahlen](summary.json) und [archivierte ursprüngliche Einordnung](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/exploratory-pilot/2026-12-07/results/ERKENNTNISSE.txt)
- [Gezielte Prüfliste](PRUEFHINWEISE_NACH_PILOT.md) und [aktueller Arbeitsplan](../../../NEXT_STEPS.md)

<!-- summary.json SHA256: a38c267d74f32c4614f5028ce9c9d16ac9d4be1d1c45cfaf65be6875199c75ff -->
