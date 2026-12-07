# EXPLORATIVER VORTEST AM 6. DEZEMBER 2026

> Historischer Stand; ursprüngliche Fassung: [VORABPLAN.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/screening/2026-12-06/VORABPLAN.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

Vor dem ersten Modellaufruf dokumentiert, keine formale externe Präregistrierung.
50 unbenutzte ARC-Challenge-Validierungsfragen, gleichwahrscheinliche Ziehung
ohne Zurücklegen aus 294 Fragen. Die fünf Fragen des Technikpiloten ausgeschlossen.
Kein Schwierigkeitsfilter, keine Auswahl nach richtigen/falschen Antworten.
Keine Filterung auf eine bestimmte Optionszahl. IDs, Seed und Eingaben gespeichert.
Zwei bisherige Qwen-Instruct-Modelle, je drei unabhängige Aufrufe: 300 Anfragen.
Nur englische Originalfragen mit numerischer Konfidenz, keine anderen Bedingungen.
Gleiche Prompts, Temperatur 0,7, top_p 1,0 und maximal 128 Ausgabetokens.
Feste Anbieter, keine automatischen Wiederholungen und keine Reparaturabfragen.
Budget 1 USD, rechnerische Reserve 0,2784 USD. Bei API-/Kostenproblemen Abbruch.
Auswertung: gültige/ungültige Antworten getrennt, Genauigkeit pro Modell,
Konfidenzverteilung, Konfidenz bei richtigen/falschen Antworten und Wiederholungsstreuung.
AUROC nur bei vorhandenen richtigen und falschen gültigen Antworten; binärer
Brier-Score bezieht sich auf die Korrektheit der gewählten Antwort, nicht alle Optionen.
Keine Signifikanztests, keine Spracheffektanalyse. Wiederholungen sind verschachtelt,
n=50 Ursprungsfragen; 150 Aufrufe je Modell sind keine 150 unabhängigen Fragen.
Keine nachträgliche Auswahl nur falsch beantworteter Fragen für die Hauptstudie.
Weitere Studienentscheidungen werden nach der Auswertung separat dokumentiert.

<!-- TXT-SHA256: 9f664090acd88bde42427e7b60081af7c2c9e7c8c5d5d460fcd75bb78e9623a5 -->
