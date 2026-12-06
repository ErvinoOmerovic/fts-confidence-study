# FTS – Antwortgenauigkeit und Konfidenz von Sprachmodellen

Dieses Repository enthält unser FTS-Forschungsprojekt. Wir untersuchen, wie sich sprachliche Veränderungen einer Frage auf die **Antwortgenauigkeit** und die **vom Modell selbst angegebene numerische Konfidenz** auswirken. Mit Konfidenz meinen wir die Sicherheit, die das Modell für seine eigene Antwort auf einer Skala von 0 bis 100 angibt.

Als technische Grundlage verwenden und erweitern wir **PRISM** (*Performance Robustness Insights through Systematic Modulation*). PRISM ist ein eigenständiges Framework des betreuenden Forschungsteams. Dieses Repository dokumentiert unsere darauf aufbauende FTS-Studie und die dafür nötigen Ergänzungen.

## Forschungsfrage

Verändern Übersetzungen, Umformulierungen und Tippfehler die Antwortgenauigkeit und die selbst angegebene Konfidenz eines Sprachmodells, obwohl die Frage inhaltlich gleich bleibt? Wir möchten insbesondere prüfen, ob Veränderungen der Konfidenz mit Veränderungen der tatsächlichen Genauigkeit zusammenpassen.

## Geplante Versuchsbedingungen

Dieselben Ursprungsfragen sollen in vier Varianten untersucht werden:

| Bedingung | Geplante Veränderung |
| --- | --- |
| Englisches Original | Unveränderte Ausgangsfrage mit Antwortoptionen |
| Deutsche Übersetzung | Frage und Antwortoptionen auf Deutsch, bei gleicher Bedeutung |
| Englische Umformulierung | Anders formulierter englischer Fragetext mit gleicher Bedeutung |
| Tippfehler | Zeichenfehler im Fragetext, bei erhaltener Bedeutung und Lesbarkeit |

Die englische Systemanweisung bleibt über die Sprachvarianten hinweg gleich. Antwortoptionen und ihre Zuordnung werden innerhalb eines Vergleichs konsistent gehalten. Veränderte Fragen werden vor den Experimenten geprüft, gespeichert und anschließend wiederverwendet. Jeder Modellaufruf erfolgt mit frischem Gesprächskontext.

Zusätzlich ist ein Vergleich **mit und ohne Konfidenzanforderung** vorgesehen, um zu prüfen, ob bereits die Aufforderung zur Sicherheitsangabe das Antwortverhalten verändert. Der Umfang dieser Kontrolle und die endgültigen Regeln für die Veränderungen sind noch festzulegen.

## Aktueller Stand

Stand: **6. Dezember 2026**

- Der vom Professor bereitgestellte PRISM-Stand ist importiert und als Ausgangsbasis gesichert.
- Das Backend ist in PyCharm mit einer vorhandenen Python-Umgebung eingerichtet.
- Ein früherer, separater technischer Pilot hat die OpenRouter-Anbindung erfolgreich geprüft. Er liegt außerhalb dieses Repositorys.
- Die vorhandenen Backend-Prüfungen wurden erneut ausgeführt: **224 Tests bestanden**, Ruff ohne Befund und Mypy ohne Fehler in 98 Quelldateien.
- ARC-Challenge ist als Datensatz festgelegt und eingebunden: 299 Validierungsfragen für Pilot und Entwicklung, 1.172 Testfragen für die Hauptstudie. Alle Lösungszuordnungen wurden nach dem Speichern und Laden geprüft.
- Ein kleiner FTS-Pilot ist vorbereitet: fünf Fragegruppen, vier Varianten, zwei Modelle und drei Wiederholungen. Konfidenzerfassung und Protokollierung sind mit simulierten Antworten getestet. Die echte OpenRouter-Ausführung wurde am 4. Dezember 2026 mit 150 Anfragen erfolgreich geprüft.
- Der technische FTS-Pilot ist abgeschlossen: 150 gültige Antworten, alle richtig, Kosten laut API 0,00287650 USD. Die Hauptstudie wurde noch nicht durchgeführt. Die fünf Fragen liefern einen Deckeneffekt; daraus folgt keine allgemeine Robustheits- oder Kalibrierungsaussage.

Die erfolgreichen Softwaretests prüfen den vorhandenen Backend-Code. Sie sind noch kein Nachweis für die wissenschaftliche Gültigkeit unserer geplanten Studie. Eine bestehende Warnung betrifft die Starlette/httpx-TestClient-Kompatibilität.

## Originalfragen Vortest vom 6. Dezember 2026

50 vorab zufällig ausgewählte, bisher ungenutzte ARC-Validierungsfragen wurden mit beiden bisherigen Modellen jeweils dreimal beantwortet: **300 Anfragen**, nur englische Originalfragen mit Konfidenz. Die Auswahl wurde vor den Antworten in Git festgehalten. Kosten laut API: **0,00601487 USD**, innerhalb des Rahmens von 1 USD.

| Modell | Richtige Antworten | Gültige Konfidenzwerte |
| --- | ---: | ---: |
| Qwen 30B Instruct | 139/150 | 150/150 |
| Qwen 235B Instruct | 142/150 | 146/150 |

Die falschen Antworten konzentrieren sich auf wenige Ursprungsfragen. Die Zahlen sind beschreibende Vortestergebnisse und keine abgesicherte Modellüberlegenheit. Vier Konfidenzfelder waren formal ungültig und wurden nicht repariert. Der Sprachvergleich ist weiterhin offen.

- [Vorabplan](docs/screening/2026-12-06/VORABPLAN.txt), [Zufallsauswahl](docs/screening/2026-12-06/selection.json) und [Chronologie](docs/screening/2026-12-06/CHRONOLOGIE.json)
- [Bericht](docs/screening/2026-12-06/results/BERICHT.txt), [alle Einzelgruppen und Wiederholungen](docs/screening/2026-12-06/results/summary.json) und [wissenschaftliche Einordnung](docs/screening/2026-12-06/results/ERKENNTNISSE.txt)
- [Archiv-Prüfsummen](docs/screening/2026-12-06/results/ARCHIV_MANIFEST.json)

Die vollständigen Rohantworten liegen lokal unter `backend/output/fts_screening_2026-12-06/` und zusätzlich im ZIP-Archiv außerhalb dieses Repositorys. Der vorherige Technikpilot bleibt unverändert erhalten. Nächste Entscheidungen betreffen Ausgabeformat, fehlende Konfidenzwerte, Bedeutungskontrolle der Sprachvarianten und die Hauptstudienplanung. Weitere Modellanfragen sind nicht gestartet.

## Nächste Schritte

Nach dem erfolgreichen Technikpilot sind die folgenden ursprünglichen Vorbereitungsschritte erledigt. Als Nächstes wird ein größerer methodischer Pilot besprochen, um Schwierigkeit und Fehlervorkommen zu prüfen; die Hauptstudie ist weiterhin offen.

1. Eine kleine Modellauswahl für den Pilot festlegen. **ARC-Challenge ist als Datensatz ausgewählt und bereits eingebunden.**
2. Die vorbereiteten Fragevarianten, richtigen Lösungen, Prompts und Einstellungen gemeinsam prüfen.
3. Nach der menschlichen Prüfung die Varianten freigeben und den ersten Live-Integrationstest planen.
4. Einen kleinen Integrationstest und anschließend einen Pilot mit wiederholten Aufrufen durchführen.
5. Anhand von Durchführbarkeit, Antwortstreuung und tatsächlichen Kosten die Hauptstudie planen und offene methodische Fragen klären.

Datensatz, Modellkennungen, Stichprobenumfang, Generationseinstellungen und Ausschlussregeln werden vor der Hauptstudie dokumentiert. Die bisherigen Vorschläge sind in [Nächste Schritte und offene Entscheidungen](docs/FTS_NEXT_STEPS.txt) zusammengefasst.

## Projektstruktur

```text
backend/          PRISM-Backend und Ansatzpunkt für die FTS-Erweiterungen
frontend/         Mitgeliefertes PRISM-Frontend
docs/             Projektdokumentation und ursprüngliche PRISM-README
setup-checks/     Berichte zur technischen Einrichtung und Prüfung
FTS_STATUS.txt    Dokumentierter Ausgangsstand und Prüfergebnisse
README.md         Überblick über unser FTS-Projekt
```

Unser Entwicklungsfokus liegt auf dem **Backend**. Das Frontend ist für die Durchführung der Studie nicht erforderlich; seine angezeigten Statistiken werden nicht ungeprüft als wissenschaftliche Auswertung übernommen.

Exposé, Paper und der frühere Ordner `Experimente` liegen derzeit außerhalb dieses Repositorys. Lokale Datenbanken und Ergebnisdateien unter `backend/output/` werden ebenfalls nicht mit Git hochgeladen.

## ARC Challenge verwenden

Im PyCharm-Terminal im Ordner `backend` ausführen:

```bash
uv run main.py benchmark --benchmarks arc_challenge_pilot arc_challenge
uv run main.py --list-benchmarks
```

Der erste Befehl lädt die festgelegte öffentliche Datensatzversion und legt die unveränderten Fragen in `backend/output/benchmarks.db` ab. Der zweite zeigt die gespeicherten Benchmarks. Diese Befehle senden keine Modellanfragen. Auf dem eingerichteten Rechner sind beide Benchmarks bereits vorhanden.

| Name in PRISM | ARC Split | Fragen | Verwendung |
| --- | --- | ---: | --- |
| `arc_challenge_pilot` | validation | 299 | Entwicklung und Pilot |
| `arc_challenge` | test | 1.172 | Spätere Hauptstudie |

Die vollständigen Bestände sind noch keine festgelegte Studien-Stichprobe. Es wurden keine Fragen herausgefiltert. Einige Fragen haben drei oder fünf Antwortoptionen; das ist beim späteren Auswahlplan zu berücksichtigen. Der Datenimport allein erfasst noch keine numerische Konfidenz. Dafür liegt jetzt eine separate kleine Pilot-Vorbereitung vor, die unten beschrieben ist.

Version, Feldzuordnung und Befehle stehen in [ARC-Dokumentation](docs/ARC_CHALLENGE.txt). Der [Importbericht](setup-checks/arc-import-2026-11-27.json) enthält die ursprünglichen Fragekennungen in PRISM-Reihenfolge und Prüfsummen. Die Rohdaten bleiben lokal; auf weiteren Rechnern lassen sie sich mit dem obigen Befehl erneut laden. Quelle: [AllenAI ARC auf Hugging Face](https://huggingface.co/datasets/allenai/ai2_arc), Clark et al. (2018), [Think you have Solved Question Answering? Try ARC, the AI2 Reasoning Challenge](https://arxiv.org/abs/1803.05457).

## FTS Pilot zur Prüfung

Der erste Technikpilot wurde am **4. Dezember 2026 vollständig live ausgeführt**. [Bericht](docs/pilot-results/2026-12-04/BERICHT.txt), [Einzelgruppen und Wiederholungsstreuung](docs/pilot-results/2026-12-04/summary.json), [wissenschaftliche Einordnung](docs/pilot-results/2026-12-04/ERKENNTNISSE.txt) und [Archiv-Prüfsummen](docs/pilot-results/2026-12-04/ARCHIV_MANIFEST.json) sind gesichert. Der Lauf bestand aus:

- fünf gezielt ausgewählte ARC-Validierungsfragen mit je vier Optionen;
- englisches Original, deutsche Übersetzung, englische Umformulierung und genau eine benachbarte Buchstabenvertauschung im englischen Fragetext;
- Qwen3 30B A3B Instruct 2507 und Qwen3 235B A22B Instruct 2507, drei Aufrufe je Kombination;
- 120 Anfragen mit numerischer Konfidenz und 30 Original-Kontrollen ohne Konfidenzanforderung;
- ein vorgeschlagener Kostenrahmen von 1 USD und eine rechnerische Planungsreserve von 0,1392 USD unter den eingestellten Tokenpreisgrenzen, ohne Gebühren oder Währungsumrechnung.

Die ursprüngliche Prüffassung bleibt erhalten. Die [delegierte Assistentenprüfung und Nutzerfreigabe](docs/pilot-review/PRUEFUNG_2026-12-04.json) ist separat dokumentiert:

- [Word-Datei mit allen fünf Fragegruppen und Prüffeldern](docs/pilot-review/FTS_Pilot_Pruefung_27.11.2026.docx)
- [Vollständiger Plan mit allen 150 System- und Benutzerprompts](docs/pilot-review/plan.json)
- [Prüfanleitung und technische Grenzen](docs/pilot-review/PRUEFEN.txt)
- [Fragen und gespeicherte Varianten](backend/data/fts_pilot/questions.json)
- [Pilot-Einstellungen und Modellkennungen](backend/config/fts_pilot.toml)

Im PyCharm-Terminal im Ordner `backend` lässt sich die kostenlose Vorschau erneut erzeugen:

```bash
uv run python -m src.fts_pilot
```

Der Standardmodus sendet keine Modellanfragen. Ungeprüfte Varianten werden weiterhin für Live-Starts gesperrt; diese fünf Varianten wurden für den beauftragten Pilot freigegeben. Die Vorlagen wurden vom Assistenten erstellt; eine unabhängige menschliche Prüfung steht aus. Eine Prüfung dieser fünf Fragen ist kein Nachweis, dass eine spätere große Stichprobe repräsentativ oder ausreichend schwierig ist.

Der Pilot verwendet PRISMs vorhandene Samples, Promptdarstellung, Antwortprüfung und Provider-Clients. Er ergänzt keinen allgemeinen Versuchsmanager. Beim abgeschlossenen Live-Lauf wurden Anfrage und Antwort, Antwortkonfidenz, Modellmetadaten, Tokenverbrauch, Kosten, Zeitstempel und Fehler unter `backend/output/fts_pilot_2026-12-04/` gespeichert. Diese lokalen Forschungsdateien sind von Git ausgeschlossen und müssen separat archiviert werden.

## Entwicklung in PyCharm

### Bestehendes Projekt weiterverwenden

In PyCharm den Ordner `backend` öffnen und als Python-Interpreter **`backend/.venv/bin/python`** auswählen. Wenn diese Umgebung bereits funktioniert, wird sie weiterverwendet.

### Einrichtung auf einem weiteren Rechner

Voraussetzungen sind Git, PyCharm, `uv` und Python 3.12 für die bisher geprüfte Umgebung. Nach dem Klonen dieses privaten Repositorys im Projektordner ausführen:

```bash
cd backend
uv sync --locked
```

Anschließend in PyCharm die dadurch eingerichtete Umgebung unter `backend/.venv/bin/python` auswählen. Die Datei `uv.lock` hält die verwendeten Abhängigkeitsversionen fest.

### Lokale Zugangsdaten

Für OpenRouter wird der API-Key ausschließlich lokal als Umgebungsvariable `OPENROUTER_API_KEY` oder in `backend/.env` hinterlegt. Die Datei ist durch `.gitignore` ausgeschlossen. Zugangsdaten gehören weder in Quellcode noch in Prompts, Ergebnisdateien, Screenshots oder Git-Commits.

### Vorhandene Backend-Prüfungen

Im Ordner `backend` ausführen:

```bash
uv run pytest
uv run ruff check
uv run mypy src tests
```

Das sind Softwareprüfungen und keine Anleitung zum Start der FTS-Experimente. Die kostenlose Pilot-Vorschau ist oben beschrieben; der erste echte Technikpilot ist abgeschlossen. Weitere Modellläufe benötigen einen neuen Versuchsplan und Auftrag.

## Nachvollziehbarkeit der Experimente

Für den vorbereiteten Pilot sind folgende Angaben vorgesehen und in lokalen Tests mit simulierten Antworten geprüft:

- Ursprungsfrage, Variantenkennung, Antwortoptionen und richtige Lösung;
- vollständige System- und Benutzerprompts sowie die rohe Modellantwort;
- extrahierte Antwort, numerische Konfidenz und Ergebnis der Korrektheitsprüfung;
- Modellkennung, verfügbarer Provider, Einstellungen, Wiederholung und Zeitstempel;
- Tokenverbrauch, verfügbare Kostenangaben und aufgetretene Fehler.

Fehlende oder ungültige Konfidenzwerte sowie technische Fehler werden gesondert ausgewiesen. Die Archivierung der Forschungsdaten ist noch festzulegen; ein Git-Commit sichert derzeit **nicht** die ausgeschlossenen lokalen Ergebnisdateien.

## Technische Grundlage und weitere Dokumentation

Der unveränderte PRISM-Ausgangsstand ist unter dem Git-Tag **`prism-import-2026-11-27`** erhalten. Er stammt aus dem bereitgestellten ZIP-Archiv; eine ursprüngliche Git-Historie war darin nicht enthalten. Die bisherige Haupt-README wurde unverändert separat aufbewahrt.

- [Ursprüngliche PRISM-README](docs/PRISM_README.md) mit den allgemeinen Backend-, Frontend- und Docker-Beispielen
- [Technische Backend-Dokumentation](backend/README.md)
- [Gesicherter FTS-Projektstand](FTS_STATUS.txt)
- [Vorschläge und offene Entscheidungen](docs/FTS_NEXT_STEPS.txt)
- [Testbericht vom Pilotstart](setup-checks/pytest-pilot-2026-12-04.xml)
- [Testbericht zur Pilot-Vorbereitung](setup-checks/pytest-pilot-preparation-2026-11-27.xml)
- [Testbericht nach der ARC-Integration](setup-checks/pytest-arc-2026-11-27.xml)
- [Testbericht des ursprünglichen Ausgangsstands](setup-checks/pytest-baseline-2026-11-27.xml)

Die PRISM-Beispiele beschreiben die allgemeine Plattform. Die konkrete Versuchskonfiguration unserer FTS-Studie wird hier schrittweise ergänzt.
