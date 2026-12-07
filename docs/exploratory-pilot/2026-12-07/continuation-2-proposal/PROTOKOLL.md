# VORSCHLAG ZUR ZWEITEN DOKUMENTIERTEN FORTSETZUNG

> Historischer Stand; ursprüngliche Fassung: [PROTOKOLL.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/exploratory-pilot/2026-12-07/continuation-2-proposal/PROTOKOLL.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

Die genehmigte erste Fortsetzung hat bei Anfrage 847 nach einem 60-Sekunden-
Timeout angehalten, weil ihre Sonderregel nur HTTP 502 abdeckte. 845 Antworten
und zwei fehlgeschlagene Versuche sind erhalten. Keine Wiederholung.

Vorgeschlagen werden nur Anfragen 848–1500 in unveränderter Reihenfolge.
Einzelne vorübergehende Serverfehler HTTP 500–599, Timeouts oder Verbindungsfehler
als fehlende Messungen speichern und jeweils mit dem nächsten unversuchten Auftrag
fortfahren. Keine Wiederholung einer Fehlanfrage, kein Anbieterwechsel und keine
Änderung von Modell, Prompt, Schema oder Timeout. Authentifizierungs-, Budget-,
Kosten- oder andere Fehler stoppen weiterhin. Bei drei aufeinanderfolgenden oder
zehn gesamten vorübergehenden Fehlern stoppen. Bisherige Fehler werden mitgezählt.
Gesamtbudget bleibt 1 USD einschließlich bekannter Kosten und Reserven für
Fehlanfragen ohne Kostenangaben. Diese Protokolländerung gilt erst nach Zustimmung.
Originale Laufdateien bleiben unverändert; alle Abschnitte werden später anhand
der globalen Sequenznummern auf Vollständigkeit und Duplikate geprüft.

<!-- TXT-SHA256: ff5589ef2f2063018a2c30f319f67027216a9c1bdd2e4828f3175cfe8a468bde -->
