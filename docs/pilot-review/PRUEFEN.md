# FTS PILOT PRUEFFASSUNG

> Historischer Stand; ursprüngliche Fassung: [PRUEFEN.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/pilot-review/PRUEFEN.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

Stand 27. November 2026

## ZUERST OEFFNEN

FTS_Pilot_Pruefung_27.11.2026.docx
Die Word-Datei enthaelt Modelle, Einstellungen, Kostenrahmen, System-Prompts
und alle fuenf Fragegruppen mit richtigen Optionen und Feldern fuer Notizen.

## BITTE PRUEFEN

1. Fragen die deutsche Uebersetzung und die englische Umformulierung wirklich
   dasselbe wie das Original? Bleibt dieselbe Option richtig?
2. Sind die deutschen Antwortoptionen bedeutungsgleich und in derselben
   Reihenfolge? Ist der Tippfehler noch lesbar und veraendert er keine Aussage?
3. Passen die beiden Modelle, die Einstellungen und 150 geplante Aufrufe?
4. Passt der vorgeschlagene Kostenrahmen von 1 USD? Die rechnerische Reserve
   unter den Tokenpreisgrenzen betraegt 0,1392 USD ohne Gebuehren oder Umrechnung.

Es wurde kein unabhaengiger LLM-Pruefer eingesetzt, keine Rueckuebersetzung
durchgefuehrt und keine menschliche Pruefung behauptet. Die Varianten sind
Entwuerfe des Assistenten und bleiben als pending markiert. Ihr koennt eure
Notizen in der Word-Datei oder im Chat mitteilen; vor dem Live-Lauf werden
entschiedene Aenderungen und der Pruefstatus in die Daten uebernommen.

## WAS BEREITS GEPRUEFT IST

## 222 Softwaretests bestanden; Ruff und Mypy erfolgreich. Konfidenzwerte 0 und

100 sowie Dezimalwerte, ungueltige Antworten, doppelte JSON-Schluessel,
fehlende Konfidenz, API-Fehler, Kostenabbrueche und Schluesselmaskierung
wurden lokal mit simulierten Antworten geprueft. Keine echte Modellanfrage.
Die Live-Schnittstelle fuer diesen Pilot ist noch nicht praktisch geprueft.
Keine Messwerte oder simulierten Antworten werden als Studienergebnis geliefert.

## VOLLSTAENDIGE PROMPTS

plan.json enthaelt alle 150 Anfragen einschliesslich voller System- und
Benutzerprompts, Original-ID, Bedingung, Wiederholung, Einstellungen und Route.
Die richtige Loesung ist fuer die lokale Auswertung enthalten, wird aber nicht
an den Modellanbieter gesendet. Die Referenz wird nur im lokalen Datensatz
und Protokoll gespeichert. Die Auswahl ist gezielt fuer einen Technikpilot,
nicht repraesentativ. Es werden keine Fragen aus dem ARC-Testsplit verwendet.

Die englische Systemanweisung ist ueber die vier Sprachbedingungen gleich.
Die Kontrolle verwendet denselben Grundtext und verlangt nur answer statt
answer und confidence. Optionskopf und Optionspositionen bleiben konstant.
Die Kontrolle deckt vorerst nur Originalfragen ab; Auswirkungen der
Konfidenzanforderung auf jede Sprachvariante lassen sich damit nicht pruefen.

## EINSTELLUNGEN

Modelle:
qwen/qwen3-30b-a3b-instruct-2507, only siliconflow/fp8
qwen/qwen3-235b-a22b-2507, only deepinfra/fp8
Die Endpoints wurden am 27. November 2026 ueber die oeffentliche OpenRouter-
Endpoint-API geprueft. Verfuegbarkeit und Preise koennen sich aendern.
Beide Modelle sind aeltere Non-Thinking-Instruct-Modelle derselben Familie.
30,5/235 Milliarden Gesamtparameter, etwa 3,3/22 Milliarden aktive Parameter.
Provider, Training und weitere Unterschiede erlauben keinen reinen kausalen
Schluss auf Modellgroesse. Weitere und aktuelle Modelle erst spaeter planen.

temperature 0.7, top_p 1.0, max_tokens 128, timeout 60 Sekunden, max_retries 0.
Feste durchmischte Anfragereihenfolge, Seed 20261127. Keine Seed-Garantie fuer
die Modellgenerierung. Drei unabhaengige Aufrufe, keine gemeinsame Historie.
Provider require_parameters=true, allow_fallbacks=false, Preisfilter je
Million Tokens: prompt <= 0.20 USD und completion <= 1.00 USD.
Die gemeldete tatsaechliche Modellkennung und Antwortmetadaten werden erhalten.

## KOSTEN UND FEHLER

Planungsreserve: 150 x (4000 x 0.20 + 128 x 1.00) / 1000000 = 0.1392 USD.

## 4000 Eingabetokens sind eine konservative Planungsannahme, keine gemessene

Tokenzahl. Der Ablauf prueft vorher auch die Promptlaenge in UTF-8-Bytes.
Das Gesamtbudget von 1 USD wird lokal anhand gemeldeter Kosten kontrolliert.
Es ist kein serverseitiges Kontolimit; bereits gesendete Anfragen lassen sich
nicht durch einen nachtraeglichen Abbruch rueckgaengig machen. Aufladegebuehren
und Waehrungsumrechnung sind nicht enthalten. Bei fehlenden Kostenangaben,
API-Fehlern oder Ueberschreiten einer Anfragereserve wird gestoppt, ohne
automatischen neuen Versuch. Ein 1-USD-Key-Limit wird am geteilten Prof-Key
nicht veraendert.

Ein JSON-Objekt ist das erwartete Ausgabeformat, keine erzwungene JSON-Schema-
Generierung. Abweichungen bleiben im Rohtext und werden als Fehler markiert.
Eine gueltige Antwort bleibt auswertbar, wenn nur die Konfidenz ungueltig ist.
Fehlende/ungueltige Antworten erhalten correct=null, nicht automatisch false.
Antwortkonfidenz ist subjektiv; sie ist kein statistisches Konfidenzintervall.

## REPRODUKTION IN PYCHARM

Im Ordner backend: uv run python -m src.fts_pilot
Das erzeugt nur einen lokalen Pruefplan und liest keinen API-Key ein.
Eine zukuenftige Live-Ausfuehrung erfordert --live und fuer jede Frage den
dokumentierten Pruefstatus approved. Aktuell wird sie deshalb abgewiesen.
Vor einem vollstaendigen Lauf ist nach der Freigabe zuerst ein kleiner
Live-Integrationstest sinnvoll; dessen Aufrufe und Kosten sind mitzuzaehlen.

## ERGEBNISSE EINES SPAETEREN LIVE-LAUFS

Jeder Lauf bekommt einen neuen Ordner unter backend/output/fts_pilot/.
plan.json: vollstaendiger Plan und Eingabe-Pruefsummen.
run.json: Laufstatus, Zeitstempel, Code-Commit und bekannte Gesamtkosten.
responses.jsonl: pro Anfrage Prompts, Modelleinstellungen, rohe Antwort,
Metadaten, Parsing, Konfidenz, Korrektheit, Tokenverbrauch, Kosten und Fehler.
Nur JSON-Lesen und Dateischreiben; keine erneute Anfrage zur Reparatur eines
Antwortformats. Kein automatisches Fortsetzen oder Ueberschreiben alter Laeufe.
Bei Unterbrechung aktuelle Sequenz im Laufstatus pruefen, bevor neu gestartet
wird: ein Abbruch kann nach Versand und vor Speicherung aufgetreten sein.
Der nicht gestreamte PRISM-Client erhaelt Metadaten; Streaming und die
generische PRISM-Ergebnisdatenbank werden dadurch nicht um Konfidenz erweitert.
Rohtexte bleiben erhalten, ausser erforderlicher Maskierung von Zugangsdaten.
Anfrageheader und der lokale API-Key werden nicht protokolliert.
Diese lokalen Ergebnisdateien sind nicht auf GitHub und muessen gesondert
archiviert werden. Der Pruefplan ist dagegen als Dokumentation versioniert.

## QUELLEN

https://huggingface.co/datasets/allenai/ai2_arc
https://arxiv.org/abs/1803.05457
https://openrouter.ai/qwen/qwen3-30b-a3b-instruct-2507
https://openrouter.ai/qwen/qwen3-235b-a22b-2507
https://openrouter.ai/docs/guides/routing/provider-selection

<!-- TXT-SHA256: b994d0baefe9af30f949f45ac440d4c689b9f0df4fe39e15228087f39000ae54 -->
