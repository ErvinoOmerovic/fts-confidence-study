# MENSCHLICHE MATERIALPRÜFUNG – 7. DEZEMBER 2026

> Historischer Stand; ursprüngliche Fassung: [PRUEFPLAN.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/material-review/2026-12-07/PRUEFPLAN.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

Vorbereitung abgeschlossen; menschliche Prüfung noch nicht vollständig.

Ziel und aktueller Stand
Nach dem erfolgreichen technischen Formatcheck das Material des größeren Piloten
auf Bedeutungserhalt und Antwortzuordnung prüfen. Die KI-Prüfung bleibt vorerst
zurückgestellt. Keine neuen Modellanfragen in diesem Schritt und keine neuen API-
Kosten. Kein Datensatz verändert, keine Lösung korrigiert, keine Frage ausgeschlossen.
Alle 50 Fragegruppen bleiben im Versuchsdatensatz pending; kein größerer Lauf.

## 150 Varianten aus 50 unveränderten Originalfragen. Zwölf vorhandene echte

Handurteile aus der eingereichten Bewertung werden nur bei exakt gleichem
Original-/Variantenpaar übernommen: vier Übersetzungen, vier Umformulierungen,
vier Tippfehler. Kennung, Dateiprüfsumme, Person und Originalzeitstempel sind im
Prüfregister erhalten. Die zwölf künstlichen Kontrollen und deren spätere
Besprechung werden nicht als Studienvarianten oder zusätzliche Materialfreigaben
gezählt. Es bleiben 138 neue Erstbewertungen.

Vorgeschlagener Ablauf
1. review-v1/START.html öffnen. Zuerst die Quellfragen 3, 20 und 35 fachlich klären.
   Originale, alle Optionen, Quelllabels und fachliche Hinweise stehen dort.
   Entscheidungen mit Person, Datum und Begründung separat exportieren.
2. Die drei Erstprüfpakete verteilen. Sie enthalten 17, 17 und 16 Originalfragen
   mit jeweils allen drei Varianten. Paket 1: 47 neue Urteile, Paket 2: 46,
   Paket 3: 45. Die jeweiligen vorliegenden Urteile sind schreibgeschützt markiert.
   Paketzuordnung vor neuen Urteilen mit Seed 2026120702 zufällig festgelegt.
   Jede prüfende Person bearbeitet mehrere Bedingungen; Bedingung und Person
   sollen nicht vollständig miteinander gekoppelt sein.
3. Je Variante pass/fail/unclear wählen. Bei fail oder unclear konkrete Textstelle
   und Grund nennen. Keine identische Wortwahl, Konfidenz, Modellantwort oder
   empirisch gleiche Schwierigkeit verlangen. Die richtige Option muss bei dieser
   Bedeutungsprüfung nicht gelöst werden. Unklare Quelllösungen getrennt behandeln.
4. Regelmäßig Zwischenstände herunterladen. Teilbewertungen sind erlaubt.
   Zum Fortsetzen dieselbe HTML-Datei öffnen und den eigenen JSON-Zwischenstand
   importieren. Auch auf einem anderen Rechner die vollständige Paketmappe
   verwenden. Fremde Pakete und veränderte Vergleichstexte werden zurückgewiesen.
5. Unabhängige Zweitprüfung durch eine jeweils andere Person: vorab 30 zufällig
   ausgewählte Paare, je zehn pro Bedingung, Seed 2026120701. Hinzu kommen alle neun
   Varianten der drei markierten Quellfragen, ohne Überschneidungen doppelt zu zählen.
   Insgesamt 37 Paare in der vorbereiteten Zweitprüfung. Ersturteile dort nicht
   anzeigen. Für jede Zweitbewertung Namen, Zeitpunkt und Unabhängigkeitserklärung
   festhalten. Ervin bewertet seine zwölf bereits geprüften Paare nicht selbst
   ein zweites Mal als unabhängige Zweitprüfung. Die Zuordnung wird beim späteren
   Zusammenführen anhand der Namen kontrolliert.
6. Alle späteren fail-/unclear-Fälle zusätzlich zweitprüfen, soweit nicht bereits
   in den 37 enthalten. Erstprüfexporte nennen diese Fallkennungen. Dafür nach
   Eingang der Erstbewertungen ein getrenntes Ergänzungspaket vorbereiten; die
   erste Zweitprüffassung bleibt erhalten. Bei Meinungsverschiedenheiten fachlich
   klären, gegebenenfalls den Professor einbeziehen. Zweitprüfung ist ein Audit,
   kein statistischer Beweis, dass alle übrigen Paare fehlerfrei sind.
7. Wenn Texte korrigiert werden müssen, eine neue Datenfassung mit Grund und
   Prüfsummen erstellen. Betroffene Paare erneut prüfen. Erst nach dokumentierter
   Klärung und gesonderter Nutzerfreigabe eine ausführbare Pilotfassung anlegen.
   Ein HTML-/JSON-Export ändert keine Freigabestatus und startet keinen API-Aufruf.

Quellfragen und fachliche Grenzen
Die offizielle festgelegte ARC-Parquet-Version wurde erneut geladen. IDs, Fragen,
Optionsreihenfolge und Antwortschlüssel aller drei Fälle stimmen mit dem lokalen
Projekt überein: Frage 3 D/4, Frage 20 C/3, Frage 35 D/4. Das ist kein Importfehler.
Der Abgleich beweist nicht die fachliche Eindeutigkeit. Die Recherche begründet
Prüfhinweise, keine endgültig korrigierten Goldlabels.

Frage 3: Unterschied zwischen kleinem Tidenhub und besonders niedrigem
Niedrigwasser. NOAA beschreibt niedrigere Hochwasser und höhere Niedrigwasser
bei Nipptiden sowie größere Tidenhübe um Neu-/Vollmond. Der Originalbegriff
„lowest tides“ benennt die Messgröße nicht eindeutig.
Quelle: https://oceanservice.noaa.gov/facts/springtide.html

Frage 20: ARC nennt verstärkte Bewässerung. Boden-/Nährstoffverluste durch
Erosion machen eine weitere Option plausibel. Das belegt keine alleinige neue
Lösung und bedarf der fachlichen Klärung.
Quelle: https://agriculture.canada.ca/en/agricultural-production/soil-and-land/soil-management

Frage 35: ARC nennt Verhalten, das die Entwicklung von Anpassungen fördert.
Bereits vorhandene Anpassungen an vielfältige Bedingungen erscheinen ebenfalls
plausibel. Fachlich klären, wie die Aussage zu interpretieren ist; erbliche
Evolution und individuelles Verhalten nicht unkritisch gleichsetzen.
Quelle: https://openstax.org/books/biology-2e/pages/18-1-understanding-evolution

Die bisherige Screeningauswertung war bei dieser Folgeplanung bereits bekannt.
Deshalb transparent dokumentieren, wann und warum Auffälligkeiten markiert wurden.
Keine Auswahl oder Änderung aufgrund gewünschter Modellleistungen/Spracheffekte.
Ein Ausschluss wäre ein begründeter, genehmigter methodischer Schritt für die
komplette Fragegruppe über alle Bedingungen und Modelle; keine automatische
Ersatzwahl leichterer Aufgaben. Quelllabels oder Analyseregeln nicht still umstellen.
Die Auswahl-, Feld- und Lösungsversion der Quelle ist im Source-Abgleich festgehalten.

Dateien und Datenschutz
START.html erklärt die offenen Quellfragen und verlinkt Erst-/Zweitprüfpakete.
PRUEFREGISTER.json bindet alle 150 Paare an die Datensatzprüfsumme; die bekannte
Vorprüfung ist mit Quelle erhalten. ZWEITPRUEFUNG_AUSWAHL.json enthält die vorab
festgelegte Auswahl. questions_snapshot.json ist eine bytegleiche Datensatzkopie.
SOURCE_VERIFICATION.json enthält den Abgleich mit der festgelegten ARC-Version.
Zwischenstände liegen nur im Browser bis zum Download. Kein automatischer Upload,
keine Hintergrundanfrage, keine Zugangsdaten und kein Git-Push. Die Mappe lässt
sich als ZIP an die eigenen Teammitglieder weitergeben; es wurde nichts versendet.

Technische Prüfung dieser Mappe
Alle 150 Paare sind genau einmal in den drei Erstpaketen enthalten. Zwölf echte
Vorurteile übernommen, 138 offen. Separate Zweitprüfung enthält 37 Paare ohne
Erstlabels; drei Quellfragen auf der Startseite. Teil-Export, Fortsetzen per Import,
Abweisung geänderter Vergleichstexte, Begründungspflicht für Auffälligkeiten und
Unabhängigkeitserklärung technisch im Browser geprüft. Kein JavaScript-Fehler und
kein horizontaler Überlauf bei 1.440 und 700 Pixeln Breite. Tests enthalten nur
technische Beispieltexte im temporären Verzeichnis, keine neuen wissenschaftlichen
Bewertungen. Backend-Code unverändert; die bestehenden 251 Backend-Tests wurden
für diesen reinen Dokumentationsschritt nicht erneut ausgeführt.

Reproduktion ohne API-Anfragen
Im PyCharm-Terminal, Arbeitsordner backend, eine neue Ausgabemappe angeben:

```bash
uv run python ../docs/material-review/2026-12-07/prepare_material_review.py --output ../docs/material-review/2026-12-07/review-reproduction --source-verification ../docs/material-review/2026-12-07/arc-source-check.json
```

Bei gleichen Eingaben bleiben Paare, Vorurteile, Paketzuordnung und Zweitprüfauswahl
gleich. Erstellungszeitstempel einer neu erstellten Fassung unterscheiden sich.
Vorhandene Mappen werden nicht überschrieben.

<!-- TXT-SHA256: 9c063d4dce1bfb3c216538634ef2aaba4432b85e9c95fb5e01c3fbf59db3dacd -->
