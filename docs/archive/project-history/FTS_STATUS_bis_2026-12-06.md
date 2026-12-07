# FTS PROJEKTSTAND

> Historischer Stand; ursprüngliche Fassung: [FTS_STATUS_bis_2026-12-06.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/archive/project-history/FTS_STATUS_bis_2026-12-06.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

Stand: 27. November 2026

Repository: https://github.com/ErvinoOmerovic/fts-confidence-study
Sichtbarkeit: privat
Lokaler Projektordner: Desktop/Master Studium/2. Semester/FTS/PRISM
Arbeitsumgebung: PyCharm, geoeffnetes Projekt backend
Interpreter: backend/.venv/bin/python

## GESICHERTER AUSGANGSSTAND

Erster Commit: 484dda895884363db6c3cf7f6eb6fb3555cf1619
Tag: prism-import-2026-11-27
Herkunft: vom Professor bereitgestelltes prism-main.zip
SHA256: c3177e53ba8391165349634509a0c45bde63357b08394d20012a0f117cb5fcf1
Alle 243 Originaldateien wurden mit dem ZIP verglichen und stimmen ueberein.
Der ZIP-Import enthaelt keine originale Git-Historie oder Upstream-Commitkennung.
Vorhandene Einrichtungsberichte in setup-checks wurden mit gesichert.
Backend und Frontend werden erhalten; der Forschungsfokus liegt auf dem Backend.
Expose, Paper und der separate Ordner Experimente liegen ausserhalb dieses Repos.

## SCHUTZ DER ZUGANGSDATEN

backend/.env wird lokal verwendet und ist durch .gitignore ausgeschlossen.
Auch .venv, .idea, Caches, Datenbanken und backend/output sind ausgeschlossen.
Vor dem ersten Commit: 249 vorgemerkte Dateien auf das tatsaechliche lokale
API-Key-Geheimnis und verbreitete Schluesselformate geprueft. Keine Treffer.
Das ersetzt keine laufende Kontrolle spaeterer Aenderungen.
API-Keys nicht in Code, Dokumentation, Ergebnisse oder Git eintragen.

## PRUEFUNG AM 27. NOVEMBER 2026

Backend-Tests: 182 bestanden.
Eine bestehende Warnung zur Starlette/httpx-TestClient-Kompatibilitaet.
Ruff: alle Pruefungen bestanden.
Mypy: keine Fehler in 95 Quelldateien.
Testbericht: setup-checks/pytest-baseline-2026-11-27.xml
Pruefungen verwenden die vorhandene Umgebung und uv mit Offline-Aufloesung.
Keine echten Modellanfragen wurden fuer diese Sicherung ausgefuehrt.
Frontend-Pruefungen wurden nicht erneut ausgefuehrt.

## FORSCHUNGSSTAND

Ein frueherer separater technischer Pilot hat die OpenRouter-Verbindung gezeigt.
Das ist noch kein methodischer Pilot innerhalb von PRISM.
Numerische Konfidenzerfassung und vollstaendige Forschungsprotokollierung
muessen fuer den konkreten Studienablauf noch integriert und geprueft werden.
Die bestehenden PRISM-Tests belegen nicht die Gueltigkeit der FTS-Studie.

## ERGEBNISSE DES MEETINGS VOM 23. NOVEMBER 2026

Datensaetze duerfen begruendet ausgewaehlt oder ergaenzt werden.
Klein anfangen, moeglichst mehr als ein Modell, guenstige Modelle bevorzugen.
Dieselbe Frage anfangs etwa dreimal mit frischem Kontext wiederholen.
Uebersetzungen und Umformulierungen einmal erzeugen, pruefen und speichern.
Keine feste Hauptstudiengroesse oder verbindliche Modellliste bestaetigt.
Umfang der Kontrollbedingung ohne Konfidenzanforderung bleibt offen.
Repository-Updates bei Bedarf statt nach einem festen Zeitplan.

Naechste Entscheidungen und begruendete Vorschlaege stehen in
docs/FTS_NEXT_STEPS.txt. Diese Vorschlaege sind noch keine Studienfestlegung.

## ARC-INTEGRATION AM 27. NOVEMBER 2026

ARC-Challenge wurde von der Gruppe als Datensatz festgelegt.
Die bestehenden Datenkonverter unterstuetzen jetzt verschachtelte Optionsfelder
und explizite Antwortlabels. Kein separates Versuchsframework hinzugefuegt.
arc_challenge_pilot: validation, 299 Fragen.
arc_challenge: test, 1.172 Fragen.
Beide vollstaendig und unveraendert in backend/output/benchmarks.db gespeichert.
Alle 1.471 Frage-/Options-/Loesungszuordnungen nach DB-Roundtrip verifiziert.
Revision: 210d026faf9955653af8916fad021475a3f00453.
Quell-IDs in Reihenfolge und Pruefsummen im versionierten ARC-Importbericht.

## 196 Backend-Tests bestanden; Ruff und Mypy erfolgreich.

Die oben aufgefuehrten 182 Tests beziehen sich auf den Ausgangsstand.
Neue Berichte: setup-checks/pytest-arc-2026-11-27.xml und
setup-checks/arc-import-2026-11-27.json.
Keine Modellanfragen. Noch keine Konfidenzerfassung oder FTS-Varianten erzeugt.

## PILOT-VORBEREITUNG AM 27. NOVEMBER 2026

Die vorgeschlagenen beiden Qwen-Modelle und die vier Fragebedingungen wurden
als Basis fuer die Vorbereitung akzeptiert. Noch keine Live-Ausfuehrung.
Fuenf gespeicherte Fragegruppen aus ARC validation: Indizes 0, 1, 3, 4, 5.
Varianten vom Assistenten vorbereitet; unabhaengige menschliche Pruefung offen.
Geplanter Umfang: 120 Konfidenzanfragen und 30 Original-Kontrollen.
Separate Einstellungen: backend/config/fts_pilot.toml.
Separate Daten: backend/data/fts_pilot/questions.json.
Kleines Pilotmodul nutzt PRISM-Samples, Antwortvergleich und Provider-Clients.
Vorbereitung und Standardmodus senden keine Modellanfragen.
Pruefunterlagen: docs/pilot-review/ mit Word-Datei, Plan und Pruefanleitung.

## 222 Tests bestanden; Ruff erfolgreich; Mypy ohne Fehler in 97 Quelldateien.

Testbericht: setup-checks/pytest-pilot-preparation-2026-11-27.xml.
Transport des Pilots: Zeitlimit 60 Sekunden, SDK-Wiederholungen 0.
API-Response-Metadaten werden im bestehenden nicht gestreamten Client erhalten.
Die generische PRISM-Datenbank und das Frontend erfassen damit weiterhin
nicht automatisch die zusaetzlichen Konfidenzfelder des separaten Pilots.

## LIVE-PILOT AM 4. DEZEMBER 2026 ABGESCHLOSSEN

Prüfung vom Nutzer delegiert; durch Assistenten geprüft, keine unabhängige menschliche Validierung.

## 150 Anfragen einschließlich 2 Vorab-Anfragen, 120 mit Konfidenz, 30 Kontrollen.

Alle Antworten und angeforderten Konfidenzwerte gültig. Keine API-/Formatfehler.
Gemeldete Kosten: 0,00287650 USD; keine weiteren Experimente gestartet.
Alle Antworten richtig. Die fünf Fragen liefern einen Deckeneffekt.
Bericht, Ergebnisse und Grenzen: docs/pilot-results/2026-12-04/.
Vollständiges lokales Archiv: Documents/ChatGPT/FTS/results/FTS_Pilot_2026-12-04.zip.
Rohdaten bleiben lokal. Aggregierte Ergebnisse und Hashmanifest sind versioniert.
Eine unabhängige gemeinsame Datensicherung muss die Gruppe zusätzlich vereinbaren.

## ORIGINALFRAGEN-VORTEST AM 6. DEZEMBER 2026 ABGESCHLOSSEN

## 50 Zufallsfragen aus 294 ungenutzten Validierungsfragen; Seed 20261206.

300 echte Anfragen: zwei Modelle, je drei Wiederholungen, nur Original mit Konfidenz.
Alle Antworten gültig; Qwen 30B 139/150, Qwen 235B 142/150 richtig.
Vier formal fehlende Konfidenzwerte bei Qwen 235B, unverändert als fehlend behandelt.
Gemeldete Kosten: 0,00601487 USD; keine API-Fehler oder Wiederholungsanfragen.
Vorabplan und Auswahl in Commit 081386e vor der Ausführung festgehalten.

## 224 Tests, Ruff und Mypy erfolgreich. Berichte und Chronologie: docs/screening/2026-12-06/.

Vollständiges lokales ZIP: Documents/ChatGPT/FTS/results/FTS_Screening_2026-12-06.zip.
Keine Sprachvarianten im neuen Vortest, keine nachträgliche Auswahl nach Ergebnis.
Weitere Protokollentscheidungen und Hauptstudie bleiben offen.

<!-- TXT-SHA256: 8c777fcc0b1f1149e7ec0bc586fd5bd77ade6750366b469827bf8deff16b800f -->
