# EINGANG DER HANDPRÜFUNG – 6. DEZEMBER 2026

> Historischer Stand; ursprüngliche Fassung: [BERICHT.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/quality/2026-12-06/human-review-01/BERICHT.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

Die eingereichte JSON-Datei wurde formal gegen die unveränderte Prüffassung
geprüft und bytegleich archiviert. 24 vollständige, eindeutige Bewertungen;
Originale und Varianten stimmen mit den vorbereiteten Paaren überein. Name,
Zeitstempel und Erklärung zur unabhängigen Bewertung sind vorhanden. Diese
Erklärung wurde dokumentiert; die tatsächliche Durchführung ist nicht technisch
unabhängig nachweisbar.

Ursprüngliche Blindbewertung
19 pass, 4 fail, 1 unclear. Alle zwölf echten Varianten wurden mit pass bewertet.
Bei den zwölf künstlichen Kontrollen stimmen zehn ursprüngliche Labels mit den
vorab erwarteten Labels überein. Das ist keine Bewertung der Prüferleistung einer
KI; es liegen weiterhin keine echten Judge-Antworten vor. Zwölf unauffällige echte
Varianten belegen nicht, dass alle 150 Varianten bedeutungsgleich sind.

Klärung vor echten KI-Prüfanfragen
Fall 018: Im Original stehen Copper, Rubber, Glass. Die Übersetzung enthält
Gummi, Kupfer, Glas. Die ersten beiden Positionen wurden vertauscht. Nach dem
festgelegten Design müssen Antwortpositionen gleich bleiben. Der Nutzer bestätigt,
dass die Vertauschung übersehen wurde; separate Einordnung nun fail.
Fall 024: causal relationship wird zu casual relationship. Die ursprüngliche
Notiz erkennt das Bedeutungsproblem bereits; Urteil zunächst unclear. Nach
Abwägung ordnet der Nutzer die Variante als verändert ein; separate Einordnung fail.

Damit entsprechen nach dokumentierter Klärung alle zwölf Kontroll-Einordnungen
den Erwartungen. Die originale Datei und ihre Labels bleiben unverändert. Die
geklärten Labels sind keine nachträglich als blind auszugebenden Handurteile.
Die zwölf natürlichen Labels wurden nicht verändert.

Methodischer Umgang
Der bestehende v1-Validator wertet die unveränderte Blinddatei aus und wendet die
separaten Klärungen nicht automatisch an. Sein ursprünglicher Kontrollvergleich
würde 10/12 ergeben. Vor einer späteren Screeningentscheidung ist eine getrennte,
ausdrücklich auf KLAERUNGEN.json bezogene Auswertung zu dokumentieren. Die originalen
Vergleiche müssen neben den geklärten Werten sichtbar bleiben. Die Anforderungen
an zwölf korrekte KI-Kontrollurteile und die natürlichen Vergleiche werden dadurch
nicht gelockert. Kein stilles Umschreiben der Datei oder der Kontrolllabels.

Zustand
Keine echten KI-Prüfanfragen, keine neuen API-Kosten, keine Freigabe der 150
Versuchsvarianten und kein Push. Bestehende Forschungsdaten unverändert.
Nächster vorgeschlagener Schritt: die 24 KI-Kalibrierungsanfragen mit GPT-4.1 mini
nach ausdrücklichem Auftrag durchführen. Planungsreserve 0,0674304 USD. Die
anschließenden 150 Screeninganfragen sind davon nicht umfasst.

<!-- TXT-SHA256: be48035144d4e63b879b7c98d3e579e27366365a5e5492abc29bac4c0bf4a15b -->
