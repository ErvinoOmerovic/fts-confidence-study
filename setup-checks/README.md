# Softwareprüfungen und Importnachweise

Hier liegen datierte technische Nachweise. Erfolgreiche Softwaretests prüfen Code und Datenverarbeitung; sie ersetzen keine wissenschaftliche Validierung der Studie.

| Stand | Prüfbericht | Einordnung |
| --- | --- | --- |
| 07.12.2026 vor der Versionssicherung | [pytest-pre-push-2026-12-07.xml](pytest-pre-push-2026-12-07.xml) | Erneut 265 Tests bestanden; Ruff und Mypy erfolgreich |
| 07.12.2026 nach der explorativen Auswertung | [pytest-exploratory-analysis-2026-12-07.xml](pytest-exploratory-analysis-2026-12-07.xml) | 265 Tests bestanden; damaliger vollständiger Backend-Stand |
| 07.12.2026 vor dem explorativen Lauf | [pytest-exploratory-2026-12-07.xml](pytest-exploratory-2026-12-07.xml) | Historischer Softwarestand vor der Erhebung |
| 07.12.2026 Formatcheck | [pytest-format-check-2026-12-07.xml](pytest-format-check-2026-12-07.xml) | Formatverarbeitung und Parser |
| 06.12.2026 Qualitätsprüfung | [pytest-quality-2026-12-06.xml](pytest-quality-2026-12-06.xml) | Technische Prüfung des vorbereiteten, nicht live validierten KI-Prüfers |
| 27.11.2026 Datenimport | [arc-import-2026-11-27.json](arc-import-2026-11-27.json) | Quell-IDs, Reihenfolge und Prüfsummen der ARC-Bestände |
| 27.11.2026 Ausgangsstand | [pytest-baseline-2026-11-27.xml](pytest-baseline-2026-11-27.xml) | Ursprünglicher PRISM-Import |

Weitere XML-Dateien dokumentieren Zwischenschritte. Die undatierten Dateien `pytest.xml`, `ruff.md`, `mypy.md`, `dependencies.md` und `cli-help.md` sind ältere Einrichtungsnachweise und kein automatischer aktueller Status.

Die letzten dokumentierten Prüfungen umfassen außerdem Ruff ohne Befund und Mypy ohne Fehler in 101 Quelldateien. Eine bestehende Warnung betrifft die Starlette/httpx-TestClient-Kompatibilität. Bei neuen Backend-Änderungen die in [AGENTS.md](../AGENTS.md) vorgeschriebenen Prüfungen erneut ausführen.

Die [Abschlussprüfung vom 07.12.2026](pre-push-2026-12-07.json) enthält zusätzlich die erneute Offline-Reproduktion der Pilotanalyse sowie die Dokumentations-, Integritäts- und Git-Ausschlussprüfungen.

Die früheren TXT-Prüflogs wurden ohne Inhaltsänderung als Markdown-Codeblöcke übernommen; Originale und Prüfsummen sind im [Migrationsprotokoll](../docs/maintenance/2026-12-07/markdown-migration.json) nachgewiesen.

Nach der Umstellung auf ausschließlich Markdown: [265 bestandene Tests](pytest-markdown-only-2026-12-07.xml) und [Nachweis identischer Kennzahlen bei reiner Markdown-Ausgabe](markdown-only-2026-12-07.json). Ruff und Mypy erfolgreich; die bekannte Starlette/httpx-Warnung besteht weiter.
