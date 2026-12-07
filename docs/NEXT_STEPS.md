# Nächste Schritte nach dem explorativen Piloten

Stand: **7. Dezember 2026**. Grundlage sind die [abgeschlossenen Pilotbefunde](exploratory-pilot/2026-12-07/results/ERKENNTNISSE.md). Die folgenden Punkte sind offene Arbeiten und Entscheidungen, keine bereits erfolgte Validierung oder Startfreigabe.

## 1. Bedeutungsäquivalenz gezielt prüfen

Die drei deutschen Varianten mit Genauigkeitsrückgang bei Qwen3 30B fachlich und sprachlich kontrollieren:

| Frage | ARC-Kennung | Thema |
| --- | --- | --- |
| 1 | `MCAS_2013_8_29421` | Kühlung durch Verdunsten von Schweiß |
| 2 | `Mercury_7131828` | Beziehung zwischen Stechmücken und Menschen |
| 44 | `Mercury_176015` | Unterscheidung von Salz und Zucker |

Zusätzlich Verbesserungen und Verschlechterungen der anderen Bedingungen sowie eine unabhängig ausgewählte Stichprobe unauffälliger Varianten prüfen. Die [diagnostische Prüfliste](exploratory-pilot/2026-12-07/results/PRUEFHINWEISE_NACH_PILOT.md) wurde nach dem Lauf anhand der Ergebnisse erstellt; sie ist keine unabhängige Bestätigung eines Effekts.

Die vorhandene [Handprüfmappe](material-review/2026-12-07/PRUEFPLAN.md) bleibt nutzbar. Es besteht weiterhin Teilprüfung: zwölf von 150 Varianten geprüft, 138 nicht vollständig inhaltlich geprüft. Notizen und Entscheidungen getrennt von den aktuellen Messdaten speichern.

## 2. Drei offene ARC-Referenzen fachlich klären

- Frage 3, `Mercury_7171938`: Bezug auf Wasserstand oder Tidenhub.
- Frage 20, `Mercury_7044100`: mehrere plausible Ursachen für Nährstoffverlust.
- Frage 35, `Mercury_7144795`: Eindeutigkeit von Anpassungsfrage und Lösung.

Vor der Hauptstudie eine einheitliche Regel für strittige Referenzlabels vereinbaren. Die aktuelle Hauptbeschreibung mit allen 50 Fragen und die zusätzliche 47-Fragen-Betrachtung bleiben unverändert erhalten. Eine mögliche spätere Entscheidung bestätigt keine rückwirkend korrigierte Pilotlösung.

## 3. Hauptstudie gemeinsam festlegen

| Entscheidung | Warum sie offen ist |
| --- | --- |
| Modellumfang und gegebenenfalls weitere Modellfamilien | Bisher nur zwei Modelle derselben Familie |
| Zahl unabhängiger Ursprungsfragen und Wiederholungen | 150 Aufrufe je Zelle waren nur 50 Fragen; wenige Fehler begrenzen Konfidenzdiagnostik |
| Qualitätsverfahren für die Varianten | Aufwand, Fehlerrisiko und manuelle Stichproben festlegen; KI-Prüfer ist zurückgestellt |
| Umfang der Kontrolle ohne Konfidenz | Im Pilot nur englische Originale; Umfang der Hauptstudie noch zu entscheiden |
| Umgang mit Referenzproblemen und technischen Ausfällen | Einheitliche Regeln vor der Erhebung definieren |
| Analyseplan und Trennung von Pilot und Hauptstudie | Abhängige Wiederholungen, vollständige Fragepaare und fehlende Messungen berücksichtigen |

Modelle und Fragen nicht ausschließlich danach auswählen, ob ein gewünschter Spracheffekt sichtbar wird. Die Aussagegrenzen des Piloten zur Stichprobenplanung verwenden. Der ARC-Testsplit wurde in diesem Pilot nicht genutzt.

## 4. Sicherung und Vorbereitung vor einem Push

Die Gruppe muss die gemeinsame Ablage der vollständigen lokalen Forschungsarchive festlegen. Git enthält Dokumentation, Code und gespeicherte Materialien, aber nicht die ausgeschlossenen Rohantworten unter `backend/output/`.

Vor einem späteren Push den lokalen Änderungsstand einschließlich bereits vorher vorhandener Codeänderungen prüfen. Diese Dokumentationsbereinigung startet keinen Modelllauf, setzt keine Hauptstudie in Gang und führt keinen Push aus.
