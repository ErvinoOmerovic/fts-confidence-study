# EXPLORATIVER METHODISCHER PILOT – 7. DEZEMBER 2026

> Historischer Stand; ursprüngliche Fassung: [VORABPLAN.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/exploratory-pilot/2026-12-07/VORABPLAN.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

Vor der ersten Anfrage dieses Laufs dokumentiert. Keine externe Präregistrierung.
Die Ergebnisse der früheren Technik- und Originalfragen-Vortests waren bekannt.

Ziel
Durchführbarkeit, Ausgabequalität, Antwortgenauigkeit nach ARC-Referenz und selbst
angegebene Konfidenz über vier Sprachbedingungen beschreiben. Probleme des
Versuchsaufbaus erkennen und die spätere Hauptstudie vorbereiten. Ergebnisse sind
vorläufig; unvollständige Bedeutungsprüfung erlaubt keine abgesicherte kausale
Aussage über reine Spracheffekte.

Material und Auswahl
Unveränderte 50 ARC-Challenge-Validierungsfragen aus der am 06.12.2026 gespeicherten
Zufallsauswahl. Keine neue Auswahl, keine Auswahl nur falscher Antworten und keine
Ausschlüsse. Gleiche Originale, Optionen und offizielle Quelllabels. Testsplit der
späteren Hauptstudie bleibt unangetastet. Alle vier Bedingungen je Ursprungsfrage:
englisches Original, deutsche Übersetzung von Frage/Optionen, englische Umformulierung
nur des Fragetexts, genau eine benachbarte Buchstabenvertauschung im englischen
Fragetext. Keine zusätzliche Zeitdruckbedingung. Optionen/Positionsbindung bleiben
ausgenommen die deutsche Übersetzung unverändert.

Prüfstand und Ausführungserlaubnis
Zwölf echte Varianten sind manuell als bedeutungsgleich bewertet, 138 nicht
vollständig inhaltlich geprüft. Die 12 künstlichen früheren Kontrollpaare gehören
nicht zur Studien-Stichprobe. Frühere Handurteile werden nur bei exakt gleichem
Material mit Herkunft übernommen. Quelle und Status stehen je Anfrage im Plan.
Die Item-Felder human_review_status bleiben pending. Eine ausdrücklich begrenzte
explorative Ausführungserlaubnis wird separat geführt und protokolliert; sie ist
keine vollständige Materialprüfung. Die ursprüngliche Datendatei bleibt unverändert.
Die KI-Qualitätsprüfung und die umfassende Handprüfmappe werden vorerst nicht als
zwingende Startvoraussetzung dieses explorativen Laufs eingesetzt.

Quellfragen 3 (Gezeiten), 20 (Bodennährstoffe) und 35 (Anpassungen) bleiben mit ihren
vorher dokumentierten Auffälligkeiten enthalten. Der erneute Abgleich mit der
gepinnten ARC-Version bestätigt die Quelllabels, nicht deren fachliche Eindeutigkeit.
Keine stillen Korrekturen. Primäre Beschreibung umfasst alle 50 Fragen mit offiziellen
ARC-Lösungen. Ergänzende, ausdrücklich als Sensitivitätsbetrachtung gekennzeichnete
Auswertung ohne genau diese drei vorab markierten Fragen umfasst 47 Fragen; sie
ersetzt die primäre Beschreibung nicht. Kein nachträglicher Ausschluss weiterer
Fragen, um Genauigkeit oder Spracheffekte zu optimieren.

Modelle und Durchführung
Qwen3 30B A3B Instruct 2507 über siliconflow/fp8 und Qwen3 235B A22B 2507 über
deepinfra/fp8; feste Endpunkte, kein Anbieter-Fallback. Beide mit drei unabhängigen
Aufrufen je Frage/Bedingung. 50 x 4 x 2 x 3 = 1.200 Konfidenzanfragen, zusätzlich
50 x 2 x 3 = 300 Originalkontrollen ohne Konfidenz, insgesamt 1.500 Aufrufe.
Je Aufruf frischer Kontext. Gleiche englische Systemanweisung für alle
Konfidenzbedingungen, Kontrollanweisung nur ohne Konfidenzfeld. Striktes JSON-Schema:
answer als zulässige Optionsnummer, confidence numerisch 0–100 nur auf Anforderung.
Keine Beispielwerte oder nachträgliche Antwortreparatur.
Temperatur 0,7; top_p 1; maximal 128 Ausgabetokens; Transporttimeout 60 Sekunden;
SDK max_retries 0. Anfragefolge mit Random-Seed 20261206 wie vorbereitet gemischt.
Dieser Seed reproduziert die Reihenfolge, nicht die stochastischen Modellantworten.
Das Schema unterscheidet sich vom Originalfragen-Vortest; deshalb werden die
Originale neu erhoben, alte Antworten nicht als neue Ausgangsbedingung übernommen.

Kosten und Abbruch
Kostenrahmen für diesen Lauf 1 USD. Rechnerische Reserve 0,942 USD unter den
bestehenden Obergrenzen 0,2 USD/M Eingabe und 1 USD/M Ausgabe; 2.500 Eingabe- und

## 128 Ausgabetokens je Auftrag. Konservative Plausibilitätsprüfung über Prompt-/Schema-

UTF-8-Bytes plus Reserve, keine exakte Tokenzählung und keine kontoübergreifende
Ausgabensperre. Gebühren/Wechselkurse nicht eingeschlossen. Alle tatsächlichen
Kosten werden aus den Antwortmetadaten gespeichert und summiert.
Bei Anbieterfehler, fehlenden/ungültigen Kosten oder Überschreiten der Einzelreserve
stoppt die Ausführung. Keine automatische Wiederholung oder stilles Nachholen.
Teilantworten und Fehler bleiben gespeichert. Ungültige Formate werden als solche
gezählt, nicht repariert oder als fachlich falsche Antworten umgedeutet.

Vorab festgelegte Beschreibung
1. Vollständigkeit, Fehler, Formate, fehlende Werte, Modell-/Anbietermetadaten,
   Token, Kosten und Laufzeiten einschließlich eventueller Abbrüche berichten.
2. Je Modell und Bedingung Anzahl gültiger/ungültiger Antworten und offizielle
   Genauigkeit mit Nenner, Konfidenzverteilung, Konfidenz bei richtigen/falschen
   Antworten und Wiederholungsstreuung beschreiben. Kontrollen ohne erwartete
   Konfidenz nicht als fehlende Konfidenz zählen.
3. Antwortbezogene AUROC nur bei vorhandenen richtigen und falschen gültigen
   Antwort-Konfidenz-Paaren; rein beschreibend. Binärer Brier-Score bezieht sich auf
   die Korrektheit der gewählten Antwort, nicht die gesamte Optionsverteilung.
4. Sprachvergleiche je Ursprungsfrage paaren: Genauigkeit und Konfidenz zuerst
   über die drei Wiederholungen zusammenfassen, dann Bedingung minus Original
   beschreiben. Für einen gepaarten Wert vollständige gültige Wiederholungen in
   beiden betreffenden Zellen verlangen; ausgeschlossene Paare ausweisen.
   Antwortänderungen über Bedingungen und innerhalb von Wiederholungen sichtbar
   machen. Originale mit/ohne Konfidenz getrennt vergleichen.
5. Primäre 50-Fragen- und ergänzende 47-Fragen-Beschreibung parallel berichten;
   zusätzlich markierte Fragen einzeln dokumentieren. Wenige oder fehlende Fehler
   begrenzen die Aussage zu Kalibrierung, auch bei hoher Genauigkeit.
6. Keine Signifikanztests, bestätigenden Hypothesen oder nachträgliche Auswahl
   gewünschter Effekte. 150 Aufrufe je Zelle sind nur 50 Ursprungsfragen; Wiederholungen
   sind verschachtelt und keine zusätzlichen unabhängigen Aufgaben.
7. Materialprobleme oder auffällige Antworten im Anschluss als neue Erkenntnisse
   festhalten. Korrekturen erst in einer getrennten Fassung; gemessene Rohdaten und
   ursprüngliche Auswertungen bleiben unverändert. Prüfung nur auffälliger Antworten
   ist kein Nachweis der Fehlerfreiheit aller übrigen Varianten.

Archivierung
Vollständige Prompts, Schema, Rohantworten, Token, Modellkennung, verfügbare
Anbietermetadaten, Konfidenz, Einstellungen, Kosten, UTC-Zeitstempel und Fehler je
Anfrage speichern. Quellstand vor dem Lauf, Abhängigkeits-Lockdatei, Datensatz,
Konfiguration und Plan werden mit Prüfsummen gesichert. Git-HEAD allein enthält
den derzeit uncommitteten lokalen Quellstand nicht vollständig. Zugangsdaten
werden nicht in Code, Protokolle oder Archive aufgenommen. Kein Push.

<!-- TXT-SHA256: 5a5a65e4ccbb04370885aeaebe871b61c94158ad84e89bffc5387ac5d0711ed6 -->
