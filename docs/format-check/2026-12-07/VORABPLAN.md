# FORMATCHECK – 7. DEZEMBER 2026

> Historischer Stand; ursprüngliche Fassung: [VORABPLAN.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/format-check/2026-12-07/VORABPLAN.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

Vor der ersten Anfrage dokumentiert, keine externe Präregistrierung.

Ziel: Prüfen, ob beide bisherigen Qwen-Modelle am festgelegten Anbieter das neue
strikte JSON-Antwortschema bei drei und vier Optionen unterstützen und einhalten.
Zwei unveränderte ARC-Validierungsfragen, jeweils beide Modelle, mit und ohne
Konfidenzanforderung, genau eine Durchführung: insgesamt acht Anfragen.
Die Auswahl stammt unverändert aus dem am 06.12. vorbereiteten Plan: erste
gezogene Frage und erste gezogene Frage mit drei Optionen. Keine Auswahl nach
richtigen/falschen Antworten. Originale, Optionen und Quelllabels bleiben gleich.

Englische Originale, Systemanweisung wie vorbereitet; JSON-Schema mit gültigen
Optionsnummern und numerischem confidence 0–100 nur in Konfidenzbedingungen.
Temperatur 0,7; top_p 1; maximal 128 Ausgabetokens; Reihenfolge Seed 20261206.
Feste Routen siliconflow/fp8 und deepinfra/fp8, kein Fallback, keine automatische
Wiederholung, keine Antwortreparatur. Timeout je Anfrage 60 Sekunden.
Die öffentliche Metadatenprüfung meldet beide Endpunkte verfügbar und Schema-
Unterstützung; das ersetzt nicht die Prüfung der tatsächlich erhaltenen Antworten.

Kostenrahmen 0,01 USD für diesen einzelnen Lauf. Reserve 0,005024 USD unter den
bestehenden Preisgrenzen 0,2 USD/M Eingabe und 1 USD/M Ausgabe. Je 2.500 Eingabe-
und maximal 128 Ausgabetokens eingeplant. Keine kontoübergreifende Ausgabensperre.
Bei Anbieterfehlern, fehlenden Kosten oder Überschreiten der Einzelreserve Stopp.
Keine automatische Wiederholung eines abgebrochenen Laufs.

Prüfkriterien: alle acht Anfragen abgeschlossen; pro Modell beide Optionszahlen
und beide Antwortmodi vorhanden; ausschließlich gültige JSON-Schlüssel und Werte;
keine abgeschnittene Antwort oder Anbieterfehler; Metadaten entsprechen der Route;
Kosten pro Antwort vorhanden und Rahmen eingehalten. Genauigkeit und Konfidenz
werden protokolliert, sind mit zwei Fragen aber keine wissenschaftlich belastbare
Leistungs- oder Kalibrierungsschätzung. Kein Erfolgsfilter nur nach richtigen Antworten.
Ein Erfolg belegt die konkrete Integration in diesem kleinen Check, keine Garantie
für jede weitere Anfrage. Ein weiterhin häufiger Wert 95 gilt nicht als Formatfehler.

Freigabe bezieht sich nur auf diesen Formatcheck. Die neue Datendatei dokumentiert
die Ausführungserlaubnis für unveränderte Originale, keine unabhängige Prüfung
synthetischer Varianten. Die bisherige pending-Datei bleibt unangetastet.
Die 50 größeren Fragegruppen bleiben pending. Keine Anfrage an GPT-4.1 mini,
kein größerer Pilot und kein Push im Rahmen dieses Schritts.

Rohdaten: backend/output/fts_format_check_2026-12-07/<Laufkennung>/
Pläne, Code-/Dateiprüfsummen, Rohantworten, Token, Kosten, Zeitstempel und Fehler
werden gespeichert. Uncommitteter Quellstand wird separat archiviert; Git-HEAD
allein bildet die aktuelle Ausführung nicht vollständig ab.

<!-- TXT-SHA256: 84d6aa79b863286b108a2ea408bc477955a24a041e2f4f26bc0011a12ec8b233 -->
