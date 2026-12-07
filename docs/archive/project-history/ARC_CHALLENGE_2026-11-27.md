# ARC CHALLENGE IM FTS PROJEKT

> Historischer Stand; ursprüngliche Fassung: [ARC_CHALLENGE_2026-11-27.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/archive/project-history/ARC_CHALLENGE_2026-11-27.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

Stand: 27. November 2026

## DATENQUELLE UND VERSION

AllenAI ARC, Teilmenge ARC-Challenge, englische Multiple-Choice-Fragen.
https://huggingface.co/datasets/allenai/ai2_arc
Festgelegte Hugging-Face-Revision:
210d026faf9955653af8916fad021475a3f00453
Lizenzangabe der Dataset Card: CC BY-SA 4.0.
Referenz: Clark et al. (2018), Think you have Solved Question Answering?
Try ARC, the AI2 Reasoning Challenge. https://arxiv.org/abs/1803.05457

## GETRENNTE BESTAENDE

arc_challenge_pilot: validation, 299 Fragen fuer Entwicklung und Pilot.
arc_challenge: test, 1.172 Fragen fuer die spaetere Hauptstudie.
Keine Filterung, keine Stichprobenauswahl, keine Umordnung.
Diese Bestandszahlen legen die Zahl der spaeteren Modellaufrufe nicht fest.

Optionenzahl im Validierungsbestand: 3 Fragen mit 3 Optionen, 295 mit 4,
1 mit 5. Im Testbestand: 4 Fragen mit 3 Optionen, 1.165 mit 4 und 3 mit 5.
Ob die Hauptstudie auf vier Optionen beschraenkt wird, ist noch offen.

## UMSETZUNG IM VORHANDENEN BACKEND

Konfiguration: backend/config/benchmarks.toml.
Frage aus question; Optionen aus choices.text; Labels aus choices.label;
richtige Loesung aus answerKey. Die Position des passenden Quell-Labels wird
auf die von PRISM verwendete einsbasierte Antwortposition abgebildet.
Ein Label B bedeutet nicht automatisch Position 2; die Zuordnung erfolgt
ueber die tatsaechliche Label-Liste. Das funktioniert auch fuer Zahlenlabels.
Inkonsistente Labels oder fehlende Antworten werden als Datenfehler abgewiesen.
Vorhandene MMLU- und Mathematik-Konfigurationen bleiben nutzbar.

Die englische Systemanweisung ist fuer beide ARC-Bestaende identisch. Aktuell
wird nur die richtige Option angefordert, noch kein numerischer Konfidenzwert.
Uebersetzung, Paraphrasen und Tippfehlervarianten sind noch nicht erzeugt.

## REPRODUKTION IN PYCHARM

Im Terminal im Ordner backend:

```bash
uv sync --locked
uv run main.py benchmark --benchmarks arc_challenge_pilot arc_challenge
uv run main.py --list-benchmarks
```

Die Befehle importieren Daten ohne Modellanfragen. Kein OpenRouter-Key ist
fuer den Datenimport erforderlich. Der erste Download benoetigt Internet.
Auf diesem Mac wurden beide Bestaende bereits vollstaendig importiert.
Die bestehende virtuelle Umgebung wird weiterverwendet.

Der Standardpfad ist backend/output/benchmarks.db. Fuer einen separaten
Import kann der benchmark-Befehl --path mit einem anderen Datenbankpfad
erhalten. Vorhandene ausreichend grosse Bestaende werden normalerweise
wiederverwendet. Nicht unbedacht --overwrite verwenden.
Die Option -n begrenzt auf die ERSTEN n Fragen und erzeugt keine zufaellige
oder repraesentative Stichprobe. Die eigentliche Auswahl muss spaeter
reproduzierbar festgelegt werden, nicht durch stillschweigende Verwendung
der ersten Fragen.

## PRUEFUNG

Alle 1.471 importierten Fragen wurden nach Speichern und erneutem Laden
gegen die gepinnte Quelle geprueft: Fragetext, Optionsreihenfolge, richtige
Loesung sowie Anerkennung der richtigen und Ablehnung einer falschen Option.
Die Quell-IDs sind innerhalb eines Splits eindeutig und die beiden Splits
haben keine gemeinsamen Quell-IDs.

PRISM speichert in seinen Samples derzeit keine eigene Quell-ID. Deshalb
enthaelt setup-checks/arc-import-2026-11-27.json die urspruenglichen IDs in
PRISM-Reihenfolge und SHA256-Pruefsummen der normalisierten Zeilen mit IDs.
sample_index ist nullbasiert, die ID eines Datenbankeintrags einsbasiert.
Nach spaeterem Filtern oder Mischen ist eine neue Zuordnung zu dokumentieren.
Die normalisierten Pruefsummen werden je Zeile aus einem JSON-Objekt mit
source_id und Sample.to_row() gebildet, mit sortierten Schluesseln,
ensure_ascii=False und einem abschliessenden Zeilenumbruch in UTF-8.

## 196 Backend-Tests bestanden. Ruff und Mypy erfolgreich.

Testbericht: setup-checks/pytest-arc-2026-11-27.xml.
Bestehende Warnung: Starlette/httpx-TestClient-Kompatibilitaet.
Die Pruefung ist ein Daten- und Softwaretest, kein wissenschaftlicher Pilot.

## LOKALE DATEIEN UND GITHUB

Die Datenbank und heruntergeladene Rohdaten werden nicht mit Git hochgeladen.
Versioniert werden Anbindung, Konfiguration, Tests, Dokumentation und der
Importbericht. Der HF-Downloadcache dieses Macs liegt ausserhalb des Repos.
API-Keys bleiben ausschliesslich lokal und sind vom Importbericht ausgeschlossen.

<!-- TXT-SHA256: aaac3125709b74e08287ca935a57c9296fe9a7ecd36b279e5ac6ec75cbd6d78e -->
