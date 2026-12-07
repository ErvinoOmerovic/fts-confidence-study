# LOKALE VORBEREITUNG – 6. DEZEMBER 2026

> Historischer Stand; ursprüngliche Fassung: [STATUS.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/method-pilot/2026-12-06/STATUS.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

Tatsächlich durchgeführt
- Bestehenden PRISM-Backend-Ausführer erweitert: optionales striktes JSON-Schema,
  deutsche Kommentare zu Planung, Auswertung, Datenschutz und Ergebnisprotokoll.
- 50 unveränderte Quellfragen aus der bisherigen Zufallsauswahl beibehalten;
  50 deutsche Übersetzungen mit Optionen, 50 englische Umformulierungen und
  50 reproduzierbare Tippfehlervarianten als ungeprüfte Entwürfe gespeichert.
- Source-Hash im Variantengenerator fixiert; eine geänderte Auswahl führt zum Stopp.
- Vollständige Prompts, Antwortschema, Modelle, Einstellungen und Zufallsreihenfolge
  für 1.500 spätere Aufrufe offline geplant und gespeichert.
- Separaten Acht-Aufrufe-Formatcheck geplant; beide Modellanbieter, Optionszahlen
  drei/vier und Antwortformate mit/ohne Konfidenz sind abgedeckt.
- Alle neuen Datensätze bleiben pending. Tests bestätigen, dass vor einer
  Freigabe weder API-Client noch Ausgabeordner eines Live-Laufs erstellt werden.
- Lokale HTML-Prüfansicht: 50 Fragegruppen, 200 Varianten, Notizexport im Browser
  erfolgreich getestet; keine JavaScript-Fehler, kein horizontaler Überlauf bei
  1.440 und 700 Pixeln Breite. Ausschnitte von Frage 1 und 20 visuell kontrolliert.
- Codeprüfung: Ruff check und check --fix erfolgreich; 230 Tests bestanden;
  Mypy ohne Fehler in 98 Dateien. Vorhandene Starlette/httpx-Abkündigungswarnung.
- Projekt-README aktualisiert; Chronologie, Prüfsummen und separates Archiv erstellt.

Wissenschaftliche Grenzen
Keine neuen empirischen Modellantworten, keine Spracheffekt- oder Kalibrierungs-
ergebnisse dieses Schritts. Die neuen Varianten sind Entwürfe. Eine unabhängige
Bedeutungsprüfung wurde nicht durchgeführt. Fachliche Hinweise zu Quellfragen
3, 20 und 35 müssen geklärt werden. Die Quelllabels bleiben unverändert.
Schemaunterstützung und tatsächliche Formatkonformität der beiden Anbieter sind
noch live zu testen. Alte Befunde werden durch das Schema nicht nachträglich
verbessert; eine Konzentration der Konfidenz auf 95 kann weiterhin auftreten.
Das Folgeexperiment ist explorativ; vorherige Ergebnisse waren bei der Planung
bekannt. Vorabplan bedeutet hier Dokumentation vor dem neuen Lauf, keine formale
Präregistrierung. Hauptstudie und deren Analyseplan sind weiterhin abzustimmen.

Kosten und Freigabe
0 neue Modellanfragen, 0 neue API-Kosten. Reserve des späteren Pilotplans 0,942 USD,
Formatcheck 0,005024 USD; keine Kontogarantie. Noch keine Freigabe zum Start.
Kein Commit und kein Push. HEAD bleibt 0aae3cd; die dokumentierten Änderungen
liegen nur lokal vor. Das separate ZIP sichert diese noch uncommittete Fassung.
Bestehende Rohdaten, Ergebnisberichte, Auswahl und Zugangsdaten unverändert.

Nächster konkreter Schritt
PRUEFUNG.html im Browser öffnen und alle 50 Fragegruppen unabhängig prüfen.
Notizen vor dem Schließen herunterladen und Entscheidungen im Prüfprotokoll mit
prüfender Person, Datum und Datenhash festhalten. Quellfragen 3/20/35 klären.
Dann zuerst den kleinen Formatcheck beauftragen; den größeren Lauf separat
nach erfolgreichen technischen Prüfungen und dokumentierter Variantenfreigabe.

Technische Referenz des neuen Antwortformats
https://openrouter.ai/docs/guides/features/structured-outputs
Die Dokumentation ersetzt den Test der konkret konfigurierten Anbieter nicht.

<!-- TXT-SHA256: 239397da34ad3297857d99c4ba616722690fc672898b9a60bfad3104a850887d -->
