# Markdown-Berichte aktualisieren

`export_markdown_reports.py` erzeugt die beiden aktuellen Berichte des explorativen Piloten direkt aus den gespeicherten JSON-Kennzahlen. Es benötigt keine TXT-Dateien, verändert keine Messdaten und sendet keine Modellanfragen.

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

## Welche Dateien automatisch erzeugt werden

- `docs/exploratory-pilot/2026-12-07/results/BERICHT.md`
- `docs/exploratory-pilot/2026-12-07/results/ERKENNTNISSE.md`

`--check` prüft diese beiden Dateien ohne Schreibzugriff. Die Ausgangsauswertung ist per Prüfsumme festgelegt; bei einer neuen Datenversion muss auch die Einordnung erneut fachlich geprüft werden.

Alle anderen Markdown-Unterlagen sind eigenständige versionierte Dokumente. Es werden keine TXT-Doppeldateien mehr erzeugt. Die Backend-Auswertungen schreiben ihre Berichte ebenfalls direkt als Markdown; die gemeinsame Darstellung liegt in `backend/scripts/markdown_reports.py`. Die numerischen Berechnungen bleiben davon getrennt.

Historische TXT-Originale und archivierte Einmalskripte lassen sich über das [Archivverzeichnis](../docs/archive/README.md) und den angegebenen früheren Git-Stand nachvollziehen. Fachliche Korrekturen erfordern eine neue dokumentierte Daten- oder Analyseversion.
