# REPRODUKTION UND DATENHERKUNFT DES EXPLORATIVEN PILOTEN

> Historischer Stand; ursprüngliche Fassung: [REPRODUKTION.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/exploratory-pilot/2026-12-07/REPRODUKTION.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

## Datengrundlage

backend/data/fts_exploratory_20261207/questions.json enthält die unveränderten

## 50 Ausgangsfragen und vier gespeicherten Varianten aus der Pilotvorbereitung.

Die separate explorative Fassung ergänzt nur Prüfstand und Ausführungserlaubnis.
Die vorige Fassung wird nicht überschrieben. Offizielle ARC-Labels bleiben gleich.
Die vollständigen Texte werden nicht während eines Modellaufrufs neu erzeugt.

## Konfiguration

backend/config/fts_exploratory_20261207.toml legt Modelle, feste Endpunkte,
Temperatur, top_p, Ausgabelimit, Schema, Auftragsreihenfolge und Budget fest.
plan.json enthält alle 1500 ursprünglichen Aufträge einschließlich fertiger
Prompts und Schema. Die individuelle Quelle des Materialprüfstands ist mitgeführt.
Der Reihenfolge-Seed reproduziert die Aufträge, nicht bitidentische API-Antworten.

## Laufabschnitte und Fehler

EXECUTION.json verweist auf den ersten Lauf. INCIDENT_249.json dokumentiert den
HTTP-502-Abbruch. continuation-proposal enthält die erste genehmigte Fortsetzung
nur noch unversuchter Aufträge. INCIDENT_847.json dokumentiert den späteren
Timeout nach 60 Sekunden. continuation-2-proposal enthält die daraufhin genehmigte
erweiterte Behandlung einzelner vorübergehender Server-, Timeout- und Verbindungsfehler.
Die jeweiligen Vorabpläne und Zustimmungen bleiben erhalten. Eventuelle weitere
Teilabschnitte werden dort mit aufgeführt. Keine Fehlanfrage wird wiederholt.

Alle Antworten und Fehler bleiben als Original-JSONL in ihren Laufordnern unter
backend/output erhalten. Die Auswertung verlangt die globalen Sequenzen 1 bis
1500 exakt einmal und in der ursprünglichen Reihenfolge. Eine fehlerhafte Anfrage
ist ein protokollierter Versuch, keine erhaltene Modellantwort. Fehlende Antworten
werden nicht als fachlich falsch bewertet und nicht imputiert. Für Fehlanfragen
ohne Kostenangabe wird eine Planungsreserve ausgewiesen; sie ist keine gemessene Gebühr.

## Quellstand

Der vor der ersten Anfrage gesicherte Source-ZIP enthält Ausführungscode,
Softwaretests, Konfiguration, Daten und uv.lock mit Dateiprüfsummen. Der Git-Commit
allein bildet die noch uncommitteten lokalen Änderungen nicht vollständig ab.
Die Analyse verwendet zusätzlich das archivierte Auswertungsmodul
backend/scripts/analyze_exploratory_20261207.py und die bestehende beschreibende
Metrikimplementierung backend/scripts/analyze_screening_20261206.py.
Die Analysecode-Prüfsumme steht im Ergebnis-JSON. Rohdaten, Code und Ergebnisdateien
werden im Gesamtarchiv anhand eines Manifests überprüfbar zusammengehalten.

## Kostenlose Auswertung bereits gespeicherter Rohdaten

Im PyCharm-Terminal mit Arbeitsordner backend:

```bash
uv run python -m scripts.analyze_exploratory_20261207 --output output/fts_exploratory_reanalysis_2026-12-07
```

Der Zielordner muss neu sein; vorhandene Auswertungen werden nicht überschrieben.
Der Befehl erzeugt ausschließlich lokale Ergebnisdateien und sendet keine Anfrage.
Bei gleichen Rohdaten, Material und Analysecode müssen die berechneten Kennzahlen
übereinstimmen. Erstellungszeitstempel einer neuen Auswertung unterscheiden sich.
Eine nachträglich veränderte Materialdatei wird anhand der ursprünglichen Prüfsumme
abgewiesen; für die Reproduktion ist die archivierte Datensatzfassung einzusetzen.

## Neue Datenerhebung

Ein erneuter Live-Lauf ist ein neuer kostenpflichtiger Vorgang und gehört nicht
zur Auswertungsreproduktion. Dafür einen neuen dokumentierten Auftrag und eine
frische Laufkennung verwenden. Alte Fortsetzungsskripte nicht erneut ausführen.
Sie sind gegen erneutes Anlegen ihrer Ausgabeordner gesperrt.
Auf diesem Rechner die bestehende .venv weiterverwenden. Auf einem neuen Rechner
kann die Umgebung mit uv sync --locked aus dem gesicherten Projektstand aufgebaut
und in PyCharm ausgewählt werden. Die lokale .env wird nicht archiviert oder in Git
abgelegt. Der API-Key wird für die reine Auswertung nicht benötigt.

## Wissenschaftliche Einordnung

Primäre Beschreibung: alle 50 Fragen, offizielle ARC-Referenzen. Ergänzend nur die
vor dem aktuellen Lauf markierten drei Fragen aus einer getrennten 47-Fragen-
Sensitivitätsbetrachtung ausnehmen. Beide Darstellungen berichten; keine stille
Bereinigung. 150 Aufrufe je Zelle entsprechen 50 Ursprungsfragen mit drei
verschachtelten Wiederholungen. Gepaarte Vergleiche werden je Ursprungsfrage aus
vollständigen gültigen Dreiergruppen gebildet. Bei fehlenden Messungen Nenner und
Ausnahmen ausweisen. Keine Signifikanztests oder bestätigten Spracheffektbehauptungen.
Zwölf synthetische Varianten sind manuell geprüft, 138 nicht vollständig geprüft.
Die Hauptstudie und die abschließende Materialvalidierung stehen weiterhin aus.

<!-- TXT-SHA256: 7d350304a9df4a82c7e31413c5685c0e16e46d312437972e55a49ad2c333ffc4 -->

## Ausgabeformat seit der Markdown-Umstellung

Die aktuelle Auswertung schreibt `BERICHT.md` und keine zusätzliche TXT-Datei. Die Zahlenberechnung bleibt unverändert. Ein neu erzeugtes `summary.json` enthält den aktuellen Analysecode-Hash und einen neuen Erstellungszeitstempel; diese Herkunftsangaben unterscheiden sich daher vom historischen Original. Die fachlichen Kennzahlen und Einzelmessungen müssen unverändert übereinstimmen.

Die frühere byteidentische TXT-Ausgabe gehört zum archivierten Quellstand. Für deren exakte Reproduktion diesen Git-Stand verwenden; Details stehen im [Archivverzeichnis](../../archive/README.md).
