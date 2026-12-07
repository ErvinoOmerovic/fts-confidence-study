# FTS-Dokumentation

**Aktueller Stand: 7. Dezember 2026.** Der explorative Pilot ist abgeschlossen; Hauptstudie und abschließende Materialvalidierung stehen aus.

## Hier anfangen

| Gesuchte Information | Datei |
| --- | --- |
| Ergebnisse des größeren Piloten als Tabellen | [Pilotbericht](exploratory-pilot/2026-12-07/results/BERICHT.md) |
| Was die Ergebnisse bedeuten und was sie nicht belegen | [Erkenntnisse](exploratory-pilot/2026-12-07/results/ERKENNTNISSE.md) |
| Aktuelle Aufgaben und Entscheidungen | [Nächste Schritte](NEXT_STEPS.md) |
| Auswertung aus gespeicherten Rohdaten wiederholen | [Reproduktion](exploratory-pilot/2026-12-07/REPRODUKTION.md) |
| Datensatzversion, Splits und Import | [ARC-Challenge](ARC_CHALLENGE.md) |
| Verlauf der Dokumentationsänderungen | [Änderungsprotokoll](CHANGELOG.md) |

## Studienphasen

| Ordner | Bedeutung und Status |
| --- | --- |
| [pilot-results/2026-12-04](pilot-results/2026-12-04/BERICHT.md) | Abgeschlossener Technikpilot; fünf Fragen, Deckeneffekt |
| [screening/2026-12-06](screening/2026-12-06/results/BERICHT.md) | Abgeschlossener Vortest mit 50 Originalfragen |
| [method-pilot/2026-12-06](method-pilot/2026-12-06/VORABPLAN.md) | Historische Vorbereitung der vier Bedingungen, kein zusätzlicher abgeschlossener Lauf |
| [format-check/2026-12-07](format-check/2026-12-07/BERICHT.md) | Acht abgeschlossene Anfragen zur technischen Formatprüfung |
| [exploratory-pilot/2026-12-07](exploratory-pilot/2026-12-07/results/BERICHT.md) | Abgeschlossener größerer Pilot mit 1.500 protokollierten Anfragen |
| [material-review/2026-12-07](material-review/2026-12-07/PRUEFPLAN.md) | Vorbereitete Handprüfung; 138 Varianten noch nicht vollständig geprüft |
| [quality/2026-12-06](quality/2026-12-06/METHODIK.md) | Vorbereiteter KI-Prüfer; Live-Prüfung zurückgestellt |
| [pilot-review](pilot-review/PRUEFEN.md) | Historische Unterlagen zur ersten Pilotfreigabe |

Die HTML-Prüfmappen enthalten lokale Notiz- und Exportfunktionen. Dafür die Dateien auf den Rechner herunterladen und im Browser öffnen; GitHub führt die HTML-Anwendung nicht als Prüfansicht aus. Einstieg in die Handprüfung: `material-review/2026-12-07/review-v1/START.html`.

## Dateiformate und Verbindlichkeit

- **Markdown (`.md`):** Lesefassungen, Projektübersicht und Anleitungen. GitHub zeigt sie formatiert an.
- **Historische TXT-Originale:** Nicht mehr im aktuellen Projektbaum. Die Originale sind extern archiviert und im früheren Git-Stand erhalten; bestehende Archivmanifeste dokumentieren weiterhin genau diesen damaligen Stand.
- **JSON / JSONL / TSV:** Maschinenlesbare Pläne, Metadaten, Einzelmessungen und Auswertung. Die Rohantworten liegen lokal unter `backend/output/` und in den Forschungsarchiven.
- **Word / PDF:** Optionale Lesefassung im [Exportordner](exports/README.md).
- **XML und Prüf-Logs:** Datierte Softwareprüfungen unter [setup-checks](../setup-checks/README.md).

Für den aktuellen Abschlussstatus gilt [STATUS_FINAL.json](exploratory-pilot/2026-12-07/STATUS_FINAL.json). Frühere `EXECUTION.json`, `INTERIM_STATUS.json` und `ZWISCHENSTAND.md` beschreiben bewusst die damaligen Laufabschnitte. Sie sind keine zusätzlichen Experimente und kein aktueller unvollständiger Stand.

Die beiden aktuellen Pilotberichte können mit [dem lokalen Exportwerkzeug](../tools/README.md) aus JSON-Kennzahlen wieder erzeugt und geprüft werden. Historische Vorabpläne sind eigenständige Markdown-Dateien und werden nicht auf heutige Entscheidungen umgeschrieben. Dateinamen mit `.txt` in alten Protokollen beziehen sich auf den archivierten Stand, nicht auf zusätzliche aktuelle Dateien.

## Wissenschaftliche Nachweise erhalten

Offizielle ARC-Labels, Rohantworten und ursprüngliche Prüfstände werden nicht nachträglich korrigiert oder durch passendere Ergebnisse ersetzt. Bei späteren Änderungen eine neue Datenversion und deren Begründung dokumentieren. Frühere Projektplanungen stehen im [Archiv](archive/README.md); die [ursprüngliche PRISM-Dokumentation](PRISM_README.md) bleibt separat erhalten.
