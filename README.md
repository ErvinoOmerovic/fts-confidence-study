# FTS – Antwortgenauigkeit und Konfidenz von Sprachmodellen

Wir untersuchen, wie Übersetzungen, Umformulierungen und Tippfehler die **Antwortgenauigkeit** und die **selbst angegebene numerische Konfidenz** von Sprachmodellen verändern. Die Konfidenz wird als Angabe von 0 bis 100 erfasst.

Die Studie baut auf dem vom betreuenden Forschungsteam bereitgestellten **PRISM-Backend** auf. PRISM ist ein eigenständiges Framework; dieses Repository enthält unsere FTS-Erweiterungen, Versuchsunterlagen und Ergebnisse. Die Entwicklungsumgebung ist **PyCharm**. Das mitgelieferte Frontend wird für die Studie nicht benötigt; seine Statistiken werden nicht ungeprüft als wissenschaftliche Auswertung verwendet.

## Aktueller Stand

**7. Dezember 2026:** Der explorative methodische Pilot ist abgeschlossen. Die Hauptstudie wurde noch nicht durchgeführt.

| Merkmal | Ergebnis |
| --- | ---: |
| Unterschiedliche ARC-Challenge-Validierungsfragen | 50 |
| Modelle / Wiederholungen je Kombination | 2 / 3 |
| Protokollierte Anfragen | 1.500 |
| Erhaltene, formal gültige Modellantworten | 1.498 |
| Fehlende Antworten nach Anbieterfehlern | 2 |
| Bekannte API-Kosten | 0,02930105 USD |

Für die beiden Fehlanfragen fehlen Kostenangaben; die zusätzliche Planungsreserve von 0,001256 USD ist keine gemessene Gebühr. Der Pilot hatte einen Kostenrahmen von 1 USD.

**Einstieg in die Ergebnisse:** [Pilotbericht mit Tabellen](docs/exploratory-pilot/2026-12-07/results/BERICHT.md), [wissenschaftliche Einordnung](docs/exploratory-pilot/2026-12-07/results/ERKENNTNISSE.md) und [nächste Entscheidungen](docs/NEXT_STEPS.md).

Die Befunde sind vorläufig: Von 150 erzeugten Varianten sind zwölf manuell geprüft, 138 nicht vollständig inhaltlich geprüft. Drei Quellfragen sind fachlich klärungsbedürftig. Die Ergebnisse begründen keine bestätigten allgemeinen Spracheffekte oder Modellrangfolge. Alle offiziellen ARC-Referenzlabels bleiben unverändert.

## Versuchsaufbau des abgeschlossenen Piloten

Dieselben Ursprungsfragen werden in vier Bedingungen mit Konfidenz untersucht:

| Bedingung | Umsetzung im Pilot |
| --- | --- |
| Englisches Original | Unveränderte Frage und Antwortoptionen |
| Deutsche Übersetzung | Frage und Optionen auf Deutsch |
| Englische Umformulierung | Fragetext umformuliert; Optionen unverändert |
| Tippfehler | Eine benachbarte Buchstabenvertauschung im englischen Fragetext |

Die englische Systemanweisung bleibt innerhalb der vier Sprachbedingungen gleich. Varianten werden gespeichert und wiederverwendet; jeder Modellaufruf beginnt mit frischem Gesprächskontext. Zusätzlich wurde das englische Original **ohne Konfidenzanforderung** abgefragt.

Untersucht wurden `qwen/qwen3-30b-a3b-instruct-2507` über `siliconflow/fp8` und `qwen/qwen3-235b-a22b-2507` über `deepinfra/fp8`. Beide Modelle gehören derselben Familie an. Konfiguration, feste Routen und Ausgabeformat stehen in [fts_exploratory_20261207.toml](backend/config/fts_exploratory_20261207.toml); der [Vorabplan](docs/exploratory-pilot/2026-12-07/VORABPLAN.md) dokumentiert den damaligen Stand.

## Dokumentation und Projektstruktur

Berichte und Anleitungen liegen ausschließlich als **Markdown** vor. Frühere TXT-Originale sind außerhalb des Repositorys archiviert und über den damaligen Git-Stand nachvollziehbar; sie werden nicht mehr als Doppeldateien mitgeführt. Einstieg und aktueller Arbeitsplan stehen in dieser README und der [Dokumentationsübersicht](docs/README.md).

```text
backend/
  config/          Versuchs- und Modellkonfigurationen
  data/            Gespeicherte Frageauswahlen und Varianten
  scripts/         Vorbereitung und Offline-Auswertung
  src/             PRISM-Backend und FTS-Ergänzungen
  tests/           Softwaretests
  output/          Lokale Rohantworten und Datenbanken; nicht in Git
frontend/          Mitgelieferte PRISM-Oberfläche
docs/              Berichte, Methodik, Prüfunterlagen und Chronologien
  archive/         Frühere Projektstände und Planungsunterlagen
  exports/         Optionale Word-/PDF-Lesefassung
setup-checks/      Datierte Softwareprüfungen und Importnachweise
tools/             Lokaler Markdown-Export; keine Modellanfragen
```

| Arbeitsstand | Dokumentation |
| --- | --- |
| Technischer Pilot vom 04.12.2026, 150 Antworten | [Bericht](docs/pilot-results/2026-12-04/BERICHT.md) |
| Originalfragen-Vortest vom 06.12.2026, 300 Anfragen | [Bericht](docs/screening/2026-12-06/results/BERICHT.md) |
| Formatcheck vom 07.12.2026, acht Antworten | [Bericht](docs/format-check/2026-12-07/BERICHT.md) |
| Explorativ durchgeführter Pilot vom 07.12.2026 | [Ergebnisse](docs/exploratory-pilot/2026-12-07/results/BERICHT.md) und [Reproduktion](docs/exploratory-pilot/2026-12-07/REPRODUKTION.md) |
| Materialprüfung und offene Quellfragen | [Prüfplan](docs/material-review/2026-12-07/PRUEFPLAN.md) |
| Vorbereiteter KI-Prüfer, derzeit zurückgestellt | [Methodik](docs/quality/2026-12-06/METHODIK.md) |

Die datierten Vorbereitungen dokumentieren damalige Entscheidungen; sie sind keine aktuelle Startfreigabe. Frühere Aussagen wie „Pilot noch nicht gestartet“ werden in diesen Originalunterlagen nicht rückwirkend geändert.

## Mit PyCharm arbeiten

### Bestehende Umgebung

Das Backend in PyCharm öffnen und den vorhandenen Interpreter **`backend/.venv/bin/python`** verwenden. Im PyCharm-Terminal ist `backend` der Arbeitsordner für die folgenden Befehle. Es wird keine zweite Umgebung benötigt.

Auf einem weiteren Rechner nach dem Klonen die Abhängigkeiten mit `uv sync --locked` einrichten und diese Umgebung in PyCharm auswählen. Die bisher geprüfte Python-Version ist 3.12; `uv.lock` fixiert die Abhängigkeiten.

### Gespeicherte Ergebnisse ohne neue API-Anfragen auswerten

```bash
uv run python -m scripts.analyze_exploratory_20261207 --output output/fts_exploratory_reanalysis_2026-12-07
```

Der Zielordner muss neu sein. Die drei ursprünglichen Laufordner unter `backend/output/` müssen vorhanden oder aus dem vollständigen Forschungsarchiv wiederhergestellt sein. Ein Git-Klon allein enthält diese ausgeschlossenen Rohdaten nicht. Einzelheiten stehen in der [Reproduktionsanleitung](docs/exploratory-pilot/2026-12-07/REPRODUKTION.md).

### Markdown-Berichte aktualisieren

```bash
uv run python ../tools/export_markdown_reports.py
uv run python ../tools/export_markdown_reports.py --check
```

Dieser Export aktualisiert die beiden aktuellen Pilotberichte aus vorhandenen JSON-Kennzahlen, verändert keine Messdaten und versendet keine Modellanfragen. Historische Markdown-Unterlagen bleiben eigenständige Dateien. Die Auswertungsmodule bleiben für die numerischen Ergebnisse zuständig. [Weitere Hinweise zum Export](tools/README.md).

### Softwareprüfungen

```bash
uv run pytest
uv run ruff check
uv run mypy src tests
```

Die erneute Abschlussprüfung am 7. Dezember 2026 ergab **265 bestandene Tests**, Ruff ohne Befund und Mypy ohne Fehler in 101 Quelldateien. Das ist eine Softwareprüfung und kein Nachweis wissenschaftlicher Validität. [Prüfberichte und Einordnung](setup-checks/README.md).

## Daten, Zugangsdaten und Sicherung

- **ARC-Challenge** ist eingebunden: 299 Validierungsfragen für Entwicklung und Pilot, 1.172 Testfragen als Bestand für die spätere Hauptstudie. Der Testsplit wurde im Pilot nicht verwendet. Revision, Feldzuordnung und Importbefehle: [Datensatzdokumentation](docs/ARC_CHALLENGE.md).
- Der API-Key liegt ausschließlich lokal in `backend/.env` oder der Umgebungsvariable `OPENROUTER_API_KEY`. `.env`, virtuelle Umgebungen, PyCharm-Dateien, Caches, Datenbanken und `backend/output/` sind von Git ausgeschlossen.
- Prompts, rohe Antworten, Konfidenzen, Fehler, Einstellungen, Modell- und Anbieterkennungen, Token, Kosten und Zeitstempel sind gespeichert. Zwei Fehlanfragen bleiben fehlende Messungen.
- Vollständige lokale Forschungsarchive liegen auf diesem Mac unter `Documents/ChatGPT/FTS/results/`. Das aktuelle Gesamtarchiv des explorativen Piloten ist `FTS_Explorativer_Pilot_2026-12-07_v2.zip`. [Archivmanifest](docs/exploratory-pilot/2026-12-07/results/ARCHIV_MANIFEST_v2.json).
- Ein Commit sichert die ausgeschlossenen Rohdaten nicht. Eine gemeinsame Sicherung der vollständigen Archive muss die Gruppe zusätzlich vereinbaren.

Neue Live-Läufe sind von der kostenlosen Auswertung zu trennen und benötigen einen dokumentierten Versuchsplan, Kostenrahmen und Auftrag. Die automatische Variantenprüfung wurde vorbereitet, aber nicht mit GPT-4.1 mini ausgeführt. Die endgültige Hauptstudienplanung ist offen.

## Herkunft und Projektgeschichte

Der PRISM-Ausgangsstand aus dem bereitgestellten ZIP ist im Git-Tag `prism-import-2026-11-27` erhalten; eine ursprüngliche Git-Historie lag im ZIP nicht vor. Die [ursprüngliche PRISM-README](docs/PRISM_README.md), [Backend-Dokumentation](backend/README.md), [historischen Projektstände](docs/archive/README.md) und [Dokumentationsänderungen](docs/CHANGELOG.md) bleiben nachvollziehbar. Exposé, Paper und der frühere Ordner `Experimente` liegen außerhalb dieses Repositorys.
