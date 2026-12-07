# METHODISCHER PILOT – ENTWURF VOM 6. DEZEMBER 2026

> Historischer Stand; ursprüngliche Fassung: [VORABPLAN.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/method-pilot/2026-12-06/VORABPLAN.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

Status: lokal vorbereitet, nicht ausgeführt und nicht zur Hauptstudie erklärt.

Ziel und Auswahl
Die vier Sprachbedingungen auf exakt denselben 50 zufällig gezogenen
ARC-Challenge-Validierungsfragen vergleichen. Keine nachträgliche Auswahl nur
falsch beantworteter Fragen. Testsplit für die Hauptstudie weiterhin unangetastet.
Die vorangegangenen Screeningantworten waren bei der Planung bereits bekannt;
dies ist eine explorative Folgeplanung, keine externe Präregistrierung.

Bedingungen
Original EN unverändert; Übersetzung DE einschließlich aller Optionen;
Umformulierung EN nur im Fragetext; Tippfehler EN genau eine benachbarte
Buchstabenvertauschung innerhalb eines gespeicherten Wortes im Fragetext.
Zahlen, Formeln und Negationen werden bei der Tippfehlererzeugung nicht verändert.
Optionen und Reihenfolge bleiben außer der deutschen Übersetzung unverändert.
Gleiche englische Systemanweisung für alle Konfidenzbedingungen. Kontrollfragen
nur für die englischen Originale und ohne Konfidenzanforderung. Zeitdruck gehört
nicht in diesen Pilot, sondern wäre eine separat abzustimmende Erweiterung.

Geändertes Antwortformat
Striktes JSON-Schema: answer als zulässige Optionsnummer; confidence numerisch
0–100 nur in Konfidenzbedingungen. Keine Beispielwerte oder Konfidenzanker.
Das Schema ändert die Messbedingung. Daher werden Originale neu erhoben;
alte freie JSON-Antworten werden nicht als neue Kontrollbasis wiederverwendet.
Unterstützung beim konkreten Anbieter muss mit einem echten kurzen Formatcheck
noch geprüft werden. Keine Zusicherung, dass die Konfidenz danach stärker streut.
Alte Antworten und fehlende Werte bleiben unverändert, ohne Reparatur.

Umfang und Einstellungen

## 50 Fragen x 4 Bedingungen x 2 Modelle x 3 Wiederholungen = 1.200 Anfragen

mit Konfidenz. Dazu 300 Originalkontrollen; zusammen 1.500 geplante Aufrufe.
Qwen3 30B A3B Instruct 2507 und Qwen3 235B A22B 2507 wie bisher,
feste Anbieter SiliconFlow/fp8 und DeepInfra/fp8, kein Fallback.
Temperatur 0,7; top_p 1; maximal 128 Ausgabetokens; kein automatischer Retry;
Timeout 60 Sekunden; neuer Kontext je Aufruf; Reihenfolge mit Seed 20261206.
Daten, Prompts, Schema, Auftragsreihenfolge und Einstellungen stehen in plan.json.

Kostenplanung, keine Ausgabe
Budget des neuen Pilotplans 1 USD; Reserve 0,942 USD unter den eingestellten
Preisobergrenzen. Eingaberahmen 2.500 Tokens je Anfrage: UTF-8-Bytes des Prompts
und des Schemas plus 256 werden als konservative Plausibilitätsprüfung verwendet.
Das ist keine exakte Tokenzählung und keine kontoübergreifende Ausgabensperre.
Preisgrenzen 0,2 USD/M Eingabetokens und 1 USD/M Ausgabetokens wie bisher.
Bei fehlenden Kosten oder Überschreiten der Einzelreserve stoppt die Ausführung.
Zusätzlicher Formatcheck: 8 Anfragen, Reserve 0,005024 USD, eigenes Budget 0,01 USD.
Beide Schritte zusammen haben derzeit eine Reserve von 0,947024 USD, ohne
Gebühren/Währungsumrechnung. Tatsächliche neue API-Kosten dieser Vorbereitung: 0.

Prüfung und Freigabe vor jeder Live-Ausführung
1. PRUEFUNG.html und PRUEFPROTOKOLL.json verwenden; alle 50 Gruppen unabhängig
   auf Bedeutungsäquivalenz, Fachbegriffe, Negationen und Antwortzuordnung prüfen.
2. Quellfragen 3 (Gezeiten), 20 (Bodennährstoffe) und 35 (Anpassungen) fachlich
   klären. Quelllabel jetzt unverändert. Keine ergebnisgeleitete Bereinigung.
   Etwaige Änderungen/Entscheidungen vor dem Lauf mit Grund und Datum erfassen.
3. Formatcheck ausdrücklich freigeben, dessen Datensatz separat genehmigen und
   den neuen Daten-/Planhash speichern. Ein technischer Erfolg ist keine
   wissenschaftliche Freigabe der 150 neuen Sprachvarianten.
4. Acht echte Formatcheck-Antworten prüfen: beide Modelle, drei/vier Optionen,
   mit/ohne Konfidenz; Rohdaten, Kosten und fehlende Werte prüfen. Bei Fehlern
   stoppen und Änderungen versionieren, keine stillen Reparaturen/Fallbacks.
5. Erst nach Variantenprüfung, Formatcheck und erneuter Zustimmung den größeren
   methodischen Pilot starten. Alle neuen Datensätze sind derzeit pending;
   der Ausführer sperrt sie vor dem Öffnen eines API-Clients.

Auswertung nach einem späteren Lauf
Gültigkeit von answer und confidence getrennt berichten; Fehlerraten einschließlich
aller geplanten Aufträge, fehlende Werte und Abbrüche transparent ausweisen.
Genauigkeit, Konfidenzverteilung, Konfidenz bei richtigen/falschen Antworten und
Streuung der Wiederholungen je Modell/Bedingung beschreiben. AUROC nur bei
beiden Klassen und ausreichenden gültigen Werten; keine belastbare Schätzung
allein aus wenigen Fehlern ableiten. Binärer Brier-Score bezieht sich auf die
Korrektheit der gewählten Antwort, nicht die gesamte Optionsverteilung.
Vergleiche gepaart nach Ursprungsfrage, Modelle getrennt; Wiederholungen sind
verschachtelt. 150 Aufrufe pro Zelle sind nur 50 Ursprungsfragen. Keine ungeprüfte
Behandlung aller Aufrufe als unabhängige Beobachtungen. Kontrollvergleich nur
innerhalb der englischen Originale. Hauptstudienentscheidungen separat festhalten.

## Reproduktion im PyCharm-Terminal, Arbeitsordner backend

```bash
uv run python scripts/prepare_method_pilot_20261206.py
uv run python -m src.fts_pilot --data data/fts_method_pilot_20261206/questions.json --config config/fts_method_pilot_20261206.toml --output output/fts_method_preparation_2026-12-06
```

Diese Befehle senden keine Modellanfragen. Der Generator prüft bei bestehender
Datei Inhaltsgleichheit und überschreibt keine geänderte Prüffassung. Für eine
Revision die alte Fassung sichern und eine neue datierte Fassung anlegen.
Prüfnotizen separat speichern; Export aus HTML ändert keine Freigabestatus.

<!-- TXT-SHA256: 7ce3ab99debef621c97ba778d0346c9b08f353a5414bf79c0572fe9299350876 -->
