# EINORDNUNG DES ORIGINALFRAGEN-VORTESTS

> Historischer Stand; ursprüngliche Fassung: [ERKENNTNISSE.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/screening/2026-12-06/results/ERKENNTNISSE.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

6. Dezember 2026

## BEOBACHTUNGEN

50 vorab zufällig ausgewählte ungenutzte ARC-Validierungsfragen; zwei Modelle,
jedes Modell dreimal je Frage befragt. Alle 300 Antworten gültig auswertbar.
Keine API-Fehler, keine Modell- oder Anbieterwechsel und keine Reparaturabfragen.
Gemeldete Kosten 0,00601487 USD. Höchstbudget 1 USD eingehalten.

Qwen 30B: 139/150 Antworten richtig (92,67 %), 11 falsch.
Auf vier der 50 Fragen mindestens ein Fehler; drei Fragen immer falsch.
150 gültige Konfidenzen: 142-mal 95 und achtmal 98.
Mittlere Konfidenz richtig 95,17, falsch 95,00. Die Selbstauskunft trennt in
dieser Stichprobe richtige und falsche Antworten kaum (beschreibende AUROC 0,529).

Qwen 235B: 142/150 Antworten richtig (94,67 %), acht falsch.
Auf drei der 50 Fragen mindestens ein Fehler; zwei Fragen immer falsch.
146 gültige Konfidenzen, Mittel bei richtigen Antworten 93,39, bei falschen 90,00.
Beschreibende AUROC 0,670. Keine statistische Überlegenheit daraus ableiten.
Bei vier Antworten war der Feldname für confidence verändert; keine stille
Reparatur oder Imputation. Zwei dieser Antworten waren richtig, zwei falsch.
Konfidenzmetriken beziehen sich daher auf 140 richtige und sechs falsche
Antworten (146 Paare), Genauigkeit dagegen auf sämtliche 150 Antworten.
Fehlende Konfidenz ist damit eine mögliche Quelle von Auswertungsverzerrung.

## GRENZEN DER AUSSAGEKRAFT

Die 19 falschen Antworten beider Modelle entfallen zusammen auf nur fünf
verschiedene Ursprungsfragen. Sie sind keine 19 unabhängigen Fehlerfälle.
Nur jeweils eine Frage pro Modell zeigte einen Antwortwechsel zwischen den
Wiederholungen. Anzahl unabhängiger Ursprungsfragen bleibt 50.

## 49 Fragen haben vier Optionen, eine Frage drei Optionen; nichts nachträglich

herausgefiltert. Die Testdaten der Hauptstudie wurden nicht verwendet.

Gegenüber dem Technikpilot ist der frühere vollständige Deckeneffekt nicht
mehr vorhanden. Dennoch sind die meisten Aufgaben für beide Modelle leicht.
Die kleine und ungleiche Zahl falscher Antworten begrenzt die Aussagekraft
von Fehlertrennung und Kalibrierung, besonders beim größeren Modell.
Keine Signifikanztests, keine Unabhängigkeitsannahme über die 150 Antworten,
keine Aussage über Deutsch, Paraphrasen oder Tippfehler aus diesem Vortest.
Der Unterschied von zwei Prozentpunkten Genauigkeit begründet hier keinen
allgemeinen Modellvergleich und keinen kausalen Effekt der Modellgröße.

## FOLGERUNGEN FÜR DIE WEITERE PLANUNG

Die Verarbeitung erzeugt auswertbare richtige und falsche Antworten bei
sehr geringen Kosten. Die kleinere Modellvariante nennt auch bei Fehlern
praktisch unverändert hohe Konfidenz. Das ist eine relevante Beobachtung,
aber kein Beweis, dass sie bei allen Aufgaben grundsätzlich unbrauchbar ist.
Vor einer größeren Untersuchung sind Ausgabeformat und Regeln für fehlende
Konfidenz festzulegen. Eine erzwungene strukturierte Ausgabe oder eine
Änderung des Prompts wäre eine Protokolländerung und ist vorab zu besprechen;
der vorliegende Lauf wurde nicht nachträglich angepasst.

Als Nächstes die vier Sprachbedingungen und Hauptstudienmodelle gemeinsam
festlegen. Varianten unabhängig auf Bedeutungserhalt prüfen und Umfang der
Hauptstudie anhand der Zielgrößen und gewünschten Genauigkeit planen.
Keine Auswahl nur der falsch beantworteten Fragen und keine Optimierung
auf gewünschte Spracheffekte. Der Datensatz wird durch die wenigen
Fehlerfälle nicht automatisch verworfen oder als endgültig geeignet erklärt.
Keine weiteren Modellanfragen ohne neuen Auftrag ausgeführt.

## REPRODUZIERBARKEIT

selection.json enthält den exakten Auswahlalgorithmus, Seed, IDs und Python-
Version. plan.json und VORABPLAN.txt wurden vor den Modellantworten in Git
festgehalten. CHRONOLOGIE.json protokolliert Auswahl, Commit, Lauf und Archiv.
Alle Einzelwerte und Wiederholungsnummern stehen in summary.json; sämtliche
Rohantworten und vollständigen Prompts bleiben im lokalen Lauf und ZIP.
Auswahl und Anfragen lassen sich reproduzieren; stochastische API-Antworten
und spätere Gewichts-/Anbieterstände können bei Wiederholung abweichen.

<!-- TXT-SHA256: 9b421edc10fa982a8a4a76f1ae4c88a60fdd75da1b6d65b54a61faf5af04014c -->
