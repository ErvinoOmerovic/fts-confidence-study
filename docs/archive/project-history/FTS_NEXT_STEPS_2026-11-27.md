# AKTUALISIERUNG ZUR PRUEFFASSUNG AM 27. NOVEMBER 2026

> Historischer Stand; ursprüngliche Fassung: [FTS_NEXT_STEPS_2026-11-27.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/archive/project-history/FTS_NEXT_STEPS_2026-11-27.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

ARC ist festgelegt und integriert. Die beiden nachfolgend vorgeschlagenen
Qwen-Modelle und die vier Bedingungen sind als Basis der Pilot-Vorbereitung
akzeptiert. Konkrete Varianten, Prompts und Einstellungen liegen jetzt in
docs/pilot-review/ zur menschlichen Pruefung. Noch kein Live-Lauf.
Die uebrigen Abschnitte enthalten die bisherigen Planungsueberlegungen.

## FTS VORSCHLAEGE FUER DEN NAECHSTEN SCHRITT

Stand: 27. November 2026. Zur Diskussion in der Gruppe.

## 1 DATENSATZ

Festgelegt am 27. November 2026: ARC-Challenge (allenai/ai2_arc).
Die Datenanbindung ist umgesetzt, Pilot- und Testsplit sind lokal gespeichert.
Englische naturwissenschaftliche Multiple-Choice-Fragen, Loesungen vorhanden.
Der Testsplit enthaelt 1.172 Fragen vor eigenen Filtern. Der Benchmark wurde
als schwierigerer ARC-Teil konstruiert, ist aber fuer aktuelle Modelle nicht
automatisch schwierig. Das muss der Pilot pruefen.
Sprachliche Fragen passen aus unserer Sicht besser zu Uebersetzung,
Umformulierung und Tippfehlern als ausschliesslich abstrakte Algebra.
Die ergaenzte PRISM-Anbindung normalisiert:
choices.text und choices.label sowie answerKey sauber auf Optionen abbilden.
Nicht alle Labels sind zwingend A bis D. Keine Annahme fester Labelkodierung.
Quell-ID erhalten; Antwortposition beim Mischen korrekt mitfuehren.

Fuer den ersten reinen Integrationstest kann das vorhandene MMLU Abstract
Algebra genutzt werden. Dessen Testsplit hat nur 100 Fragen. Es reicht daher
nicht allein fuer 500 bis 1.000 unterschiedliche Ursprungsfragen.
SciQ und OpenBookQA vorerst als Reserve. Ein Datensatz zum Einstieg haelt
den Aufwand ueberschaubar. Nicht allein nach beobachteten Effekten auswaehlen.

Quellen:
https://huggingface.co/datasets/allenai/ai2_arc
https://huggingface.co/datasets/cais/mmlu
https://huggingface.co/datasets/allenai/sciq
https://huggingface.co/datasets/allenai/openbookqa

## 2 MODELLE

Vorschlag: zunaechst zwei Qwen-Instruct-Modelle derselben Familie mit
verschiedenen Groessen, beide ohne Thinking-Modus:
- qwen/qwen3-30b-a3b-instruct-2507
- qwen/qwen3-235b-a22b-2507
Das erleichtert einen Vergleich innerhalb einer Familie. Unterschiede duerfen
trotzdem nicht ausschliesslich der Parametergroesse zugeschrieben werden.
Es sind MoE-Modelle: etwa 30,5/235 Milliarden Gesamtparameter und etwa
3,3/22 Milliarden aktive Parameter. Aktive und gesamte Parameter getrennt nennen.
Beide sind aeltere, dokumentierte Vergleichsmodelle; eine Aussage ueber alle
aktuellen Spitzenmodelle waere damit nicht abgedeckt. Fuer die Hauptstudie
nach dem Pilot eine aktuelle Vergleichsbasis und weitere Familien diskutieren.

Auf OpenRouter am 27. November 2026 gelistet, Preise je 1 Mio. Tokens ab:
30B: 0,09 USD Eingabe und 0,30 USD Ausgabe.
235B: 0,09 USD Eingabe und 0,55 USD Ausgabe.
Preise und Verfuegbarkeit sind providerabhaengig. Vor dem Lauf erneut pruefen.
Provider und relevante Einstellungen festhalten; unerwartete Wechsel vermeiden.
Keine kostenlosen Zufallsrouten als Grundlage fuer die Hauptstudie vorsehen.
OpenRouter weist Qwen3 8B derzeit als nicht verfuegbar aus.

Budgetbeispiel, keine Kostenfreigabe und keine Garantie:
150 gleichmaessig verteilte Aufrufe, je 1.000 Eingabe- und 1.000 Ausgabetokens:
75 x (0,09 + 0,30)/1.000 + 75 x (0,09 + 0,55)/1.000 = 0,07725 USD.
Ohne Uebersetzungen, Pruefmodelle, Wiederholungen nach Fehlern, Aufladegebuehren
und Waehrungsumrechnung. Reale Werte im Pilot messen. 100 EUR nicht mit einem
angezeigten API-Key-Limit von 100 USD oder verfuegbarem Guthaben gleichsetzen.

Quellen:
https://openrouter.ai/qwen/qwen3-30b-a3b-instruct-2507
https://openrouter.ai/qwen/qwen3-235b-a22b-2507
https://openrouter.ai/qwen/qwen3-8b

## 3 PILOT

Zuerst minimaler Integrationstest fuer Datenformat, Antwort und Konfidenz.
Danach moeglicher Start: 5 Ursprungsfragen x 4 Bedingungen x 2 Modelle x

## 3 Aufrufe = 120 Modellanfragen. Mit 30 Original-Kontrollen ohne numerische

Konfidenzanforderung insgesamt 150. Noch nicht ausgefuehrt oder festgelegt.
ARC-Train- oder Validierungsfragen fuer Entwicklung verwenden. Hauptstudien-
Testfragen separat halten. Fuenf Fragen pruefen Technik, nicht Effektgroessen.
Vor der Hauptstudie gegebenenfalls einen groesseren methodischen Pilot planen.
Jeder Aufruf mit frischem Kontext. Eindeutige IDs, Replikat und Reihenfolge
speichern. Verschiedene Sprachbedingungen nach Moeglichkeit durchmischen,
damit ein zeitlicher Providerwechsel nicht mit einer Bedingung zusammenfaellt.

## 4 VORSCHLAG FUER KONSTANTE BEDINGUNGEN

Englische Systemanweisung in allen Sprachvarianten beibehalten.
Original EN, Uebersetzung DE, Umformulierung EN und Tippfehler vergleichen.
Deutsch: Frage und Antwortoptionen uebersetzen.
Paraphrase und Tippfehler: zunaechst nur Fragetext aendern.
Optionen je Ursprungsfrage in allen Bedingungen identisch zuordnen.
Alle Pilotvarianten manuell pruefen und einmalig speichern.
Fuer Tippfehler zunaechst ein Zeichenfehler in einem normalen Wort, sofern
das moeglich ist; Zahlen, Einheiten, Negationen und Loesungshinweise schuetzen.
Zufaelligkeit reproduzierbar festhalten, nicht stillschweigend unlesbare oder
unveraenderte Fragen verwenden. Regel vor der Hauptstudie finalisieren.

## 5 ENTSCHEIDUNGEN DER GRUPPE

- ARC-Challenge ist festgelegt. Auswahlregeln und Stichprobenumfang klaeren.
- Vergleich innerhalb einer Familie oder zusaetzlich zwischen Familien?
- Welche aktuelle Modellgeneration soll spaeter ergaenzt werden?
- Konfidenz als numerische 0-bis-100-Angabe; Antwortformat und Parsing festlegen.
- Generationseinstellungen, Provider, maximale Antwortlaenge und Umgang mit
  fehlenden Antworten vor dem Lauf dokumentieren.
- Kontrollbedingung nur Original oder alle vier Varianten?
- Pilotumfang und kleines Kostenlimit vor dem Lauf festlegen.
- Manuelle Variantenpruefung auf die drei Teammitglieder aufteilen; unklare
  Faelle gemeinsam entscheiden. Noch keine Personen verbindlich zugewiesen.
- Eindeutige Ursprungsfragen, Bedingungen und Wiederholungen als getrennte
  Zaehleinheiten behandeln. Dreifache Aufrufe sind nicht drei neue Fragen.

## 6 NOCH MIT DEM PROFESSOR KLAEREN

- Kontrollabfragen ohne Konfidenz nur im Pilot oder auch in der Hauptstudie?
- Endgueltiger Umfang: wie viele unterschiedliche Ursprungsfragen je Modell
  und Bedingung, und welche Wiederholungszahl? Nicht schon als bestaetigt ansehen.
- Bleibt der Fokus auf numerisch selbst angegebener Konfidenz, oder werden
  weitere Verfahren aus dem breiteren Expose verbindlich erwartet?
- Falls Veroeffentlichung gewuenscht: genaue Konferenz und Fristen erfragen.
- Bei Bedarf aktuellen PRISM-Snapshot oder GitLab-Lesezugang erfragen.

Ausser der inzwischen festgelegten ARC-Auswahl dokumentiert diese Datei
Vorschlaege. Sie ersetzt keine ausdruecklichen
Gruppenentscheidungen und keine Freigabe oder Festlegung durch den Professor.

<!-- TXT-SHA256: b7a79bb5d69213b8c499379e53af3ac6c99ed45b56df4c8e1a31053bb42504bc -->
