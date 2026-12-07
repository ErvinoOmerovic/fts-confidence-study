# WISSENSCHAFTLICHE EINORDNUNG DES TECHNISCHEN PILOTEN

> Historischer Stand; ursprüngliche Fassung: [ERKENNTNISSE.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/pilot-results/2026-12-04/ERKENNTNISSE.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

4. Dezember 2026

## BEOBACHTUNGEN

150 echte Anfragen; 150 gültige richtige Antworten; 120 gültige angeforderte
Konfidenzwerte; 30 Kontrollen ohne Konfidenzanforderung. Keine Format- oder
API-Fehler. Zwei Vorab-Anfragen waren in den 150 enthalten, keine Zusatzkosten.
Gemeldete Kosten 0,00287650 USD; 23.280 Eingabe- und 1.816 Ausgabetokens.

Qwen 30B gab bei sämtlichen 60 Konfidenzanfragen genau 95 an. Damit zeigt
seine numerische Selbstauskunft in dieser Auswahl keine Differenzierung nach
Frage, Variante oder Wiederholung. Das belegt keine allgemeine Eigenschaft
aller Aufgaben oder Temperaturen.

Qwen 235B gab 52-mal 95, dreimal 85, viermal 90 und einmal 98 an. Mittelwerte:
Original 93,2; Deutsch 94,33; Umformulierung 94,67; Tippfehler 94,67.
Diese kleinen beobachteten Unterschiede sind beschreibend, kein statistisch
abgesicherter Sprach- oder Tippfehlereffekt. Alle Antworten blieben richtig.
Auch die Kontrollen ohne Konfidenzanforderung waren vollständig richtig;
wegen des Deckeneffekts zeigt dies nicht, dass die Anforderung generell
keinen Einfluss hat.

## METHODISCHE FOLGERUNGEN

Die Verarbeitung und Speicherung funktionieren bei diesen 150 Anfragen.
Die fünf gezielt gewählten Fragen sind für diese beiden Modelle offenbar
zu leicht, um Fehlerverhalten zu untersuchen. Dies gilt nicht automatisch
für den gesamten ARC-Challenge-Datensatz.

Ohne falsche Antworten ist eine AUROC zur Trennung richtiger und falscher
Antworten hier nicht definiert. Überkonfidenz bei falschen Antworten lässt
sich nicht beobachten. Numerisch mögliche andere Kennzahlen ersetzen keine
geeignete Stichprobe und werden nicht als belastbare Kalibrierung berichtet.
Wiederholungen derselben fünf Fragen erhöhen nicht die Zahl unabhängiger
Ursprungsfragen auf 150.

Nächster Vorschlag: vor einer Hauptstudie einen größeren methodischen Pilot
mit vorab definierter Auswahl aus dem Validierungsbestand besprechen.
Die Auswahl nicht nachträglich auf gewünschte Sprachunterschiede optimieren.
Gleichzeitig Tippfehlerstärke, Stichprobenumfang und endgültige Modelle
festlegen. Keine weiteren Modellanfragen ohne neuen Auftrag ausgeführt.

## QUALITÄTSSICHERUNG

Die Fragevarianten wurden vor der Ausführung auf Bedeutungserhalt,
Antwortzuordnung und Lesbarkeit geprüft. Erstellung und Prüfung der
Varianten waren nicht unabhängig voneinander. Eine separate Zweitprüfung
steht aus und sollte für die Hauptstudie ergänzt werden.

## DATEN UND BELEGE

Alle Einzelwerte stehen in den lokalen responses.jsonl-Dateien; aggregierte
Werte und Wiederholungsstreuungen in summary.json. Die ursprüngliche
Prüffassung bleibt unverändert erhalten. Das neue
Prüfprotokoll ist unter docs/pilot-review/PRUEFUNG_2026-12-04.json gespeichert.
Rohdaten, Pläne, Ausführungscode und Prüfbericht sind zusätzlich im lokalen
Archiv FTS_Pilot_2026-12-04.zip enthalten. Die Dateiprüfsummen stehen im
versionierten ARCHIV_MANIFEST.json. Diese Erkenntnisdatei wurde nach dem
Rohdatenarchiv erstellt und wird separat mit Git gesichert.

<!-- TXT-SHA256: 49c0caf904aa90746fcfa09827f8b0cf53ed3cf09f8e37c39a1e30ee8caca3e4 -->
