# ARC-Challenge im FTS-Projekt

Aktualisiert am **7. Dezember 2026**. Der Datensatz ist eingebunden; die Hauptstudien-Stichprobe ist noch nicht festgelegt.

## Datenquelle und Version

- Datensatz: [AllenAI ARC auf Hugging Face](https://huggingface.co/datasets/allenai/ai2_arc), Teilmenge `ARC-Challenge`.
- Festgelegte Revision: `210d026faf9955653af8916fad021475a3f00453`.
- Referenz: Clark et al. (2018), [Think you have Solved Question Answering? Try ARC, the AI2 Reasoning Challenge](https://arxiv.org/abs/1803.05457).
- Ursprüngliche Importdokumentation: [Stand vom 27. November](archive/project-history/ARC_CHALLENGE_2026-11-27.md).

| PRISM-Name | Split | Fragen im vollständigen Bestand | Zweck |
| --- | --- | ---: | --- |
| `arc_challenge_pilot` | `validation` | 299 | Entwicklung und Pilot |
| `arc_challenge` | `test` | 1.172 | Bestand für die spätere Hauptstudie |

Die Bestände wurden vollständig importiert. Das legt weder die spätere Stichprobengröße noch die Zahl der Modellaufrufe fest. Der technische Pilot verwendete fünf Validierungsfragen; das Screening und der explorative Pilot dieselben weiteren 50 zufällig ausgewählten Validierungsfragen. Der Testsplit wurde dafür nicht verwendet.

## Dateien und Zuordnung

| Inhalt | Ort |
| --- | --- |
| Importkonfiguration | [backend/config/benchmarks.toml](../backend/config/benchmarks.toml) |
| Vollständige lokal importierte Bestände | `backend/output/benchmarks.db`, nicht in Git |
| Ursprüngliche IDs, Reihenfolge und Prüfsummen | [Importbericht](../setup-checks/arc-import-2026-11-27.json) |
| Auswahl der 50 Fragen | [selection.json](screening/2026-12-06/selection.json) |
| Ausgeführte Fragen und Varianten des größeren Piloten | [questions.json](../backend/data/fts_exploratory_20261207/questions.json) |

Fragetext stammt aus `question`, Optionen aus `choices.text`, Optionslabels aus `choices.label` und die offizielle Lösung aus `answerKey`. Die tatsächliche Label-Liste wird auf die von PRISM verwendete einsbasierte Antwortposition abgebildet. Ein Label `B` wird daher nicht pauschal als Position 2 behandelt.

Einige Fragen enthalten drei oder fünf Optionen. Die endgültigen Auswahlregeln sind vor der Hauptstudie festzulegen. `sample_index` ist nullbasiert; die ID eines Datenbankeintrags ist einsbasiert. Beim Filtern oder Mischen muss die Quellenzuordnung erhalten bleiben.

## Import in PyCharm reproduzieren

Im Terminal mit Arbeitsordner `backend`:

```bash
uv sync --locked
uv run main.py benchmark --benchmarks arc_challenge_pilot arc_challenge
uv run main.py --list-benchmarks
```

Diese Befehle importieren Daten und senden keine Modellanfragen. Der erste Download benötigt Internet, aber keinen OpenRouter-Key. Auf dem eingerichteten Mac sind beide Bestände bereits vorhanden; die bestehende Umgebung wird weiterverwendet.

`-n` begrenzt auf die ersten Fragen und erzeugt keine Zufallsstichprobe. Vorhandene Bestände nicht unbeabsichtigt mit `--overwrite` ersetzen. Die spätere Studienauswahl muss separat dokumentiert werden.

## Prüfstand und Grenzen

Alle 1.471 importierten Fragen wurden nach dem Speichern und Laden auf Fragetext, Optionsreihenfolge und Lösungszuordnung geprüft. Der [Importbericht](../setup-checks/arc-import-2026-11-27.json) erhält Quell-IDs und Prüfsummen. Das prüft die technische Zuordnung, nicht die fachliche Eindeutigkeit jeder Referenzlösung.

Die Standard-Benchmarkanbindung und die FTS-Konfidenzerhebung sind getrennt: Die FTS-Piloten ergänzen gespeicherte Varianten, numerische Konfidenz und vollständige Protokolle. Der [größere Pilotbericht](exploratory-pilot/2026-12-07/results/BERICHT.md) dokumentiert Ergebnisse und die drei fachlich offenen Quellfragen. Offizielle ARC-Labels wurden nicht geändert.
