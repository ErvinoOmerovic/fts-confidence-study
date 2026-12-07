# Markdown-Berichte lokal aktualisieren

`export_markdown_reports.py` liest die vorhandenen TXT-Berichte und die gespeicherten JSON-Kennzahlen. Es erzeugt ausschließlich Markdown-Lesefassungen; es sendet keine Modellanfragen und ändert weder Messdaten noch historische TXT-Dateien.

Im PyCharm-Terminal mit Arbeitsordner `backend`:

```bash
uv run python ../tools/export_markdown_reports.py
uv run python ../tools/export_markdown_reports.py --check
```

Alternativ in der Projektwurzel mit dem vorhandenen Interpreter:

```bash
backend/.venv/bin/python tools/export_markdown_reports.py
backend/.venv/bin/python tools/export_markdown_reports.py --check
```

`--check` prüft ohne Schreibzugriff, ob die erzeugten Markdown-Dateien aktuell sind. Abweichungen werden als Fehler mit Dateipfaden gemeldet. Das Werkzeug benötigt nur die Python-Standardbibliothek.

## Welche Dateien erzeugt werden

- Menschlich lesbare TXT-Unterlagen unter `docs/` erhalten eine gleichnamige `.md`-Lesefassung mit Quellenhinweis. Datierte Vorabpläne behalten ihren historischen Inhalt.
- Der aktuelle größere Pilotbericht und seine Einordnung werden aus `summary.json` und `KOMPAKT.json` aufbereitet. Gemeinsame numerische Angaben werden gegeneinander geprüft; die Auswertung selbst wird nicht erneut berechnet.
- Die Root-README, Dokumentationsübersicht, aktuelle Aufgaben, aktuelle ARC-Dokumentation und Archivübersicht werden redaktionell gepflegt und nicht vom Export überschrieben.
- Technische Roh-Logs unter `setup-checks/` werden nicht in Markdown umgewandelt.

Erzeugte Berichte nicht separat bearbeiten und dadurch eine zweite Zahlenquelle aufbauen. Eine fachliche Korrektur erfordert eine neue dokumentierte Daten- oder Analyseversion. Für Layoutänderungen am Export das Werkzeug anpassen und die Lesefassungen erneut erzeugen und prüfen.
