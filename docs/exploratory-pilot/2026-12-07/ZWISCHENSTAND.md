# EXPLORATIVER PILOT – ZWISCHENSTAND AM 7. DEZEMBER 2026

> Historischer Stand; ursprüngliche Fassung: [ZWISCHENSTAND.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/exploratory-pilot/2026-12-07/ZWISCHENSTAND.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

> **Historischer Zwischenstand.** Der abgeschlossene Lauf ist in [STATUS_FINAL.json](STATUS_FINAL.json) dokumentiert.

Von 1.500 geplanten Versuchen sind 847 protokolliert: 845 Modellantworten und
zwei fehlgeschlagene Versuche. Anfrage 249 erhielt HTTP 502 von SiliconFlow.
Nach ausdrücklicher Freigabe wurde nur mit noch unversuchten Aufträgen fortgesetzt.
Anfrage 847 endete nach 60 Sekunden mit einem Timeout; die erste Sonderregel
umfasste nur HTTP 502, daher wurde erneut angehalten.

Keine Fehlanfrage wiederholt. Bekannte Kosten 0,01663591 USD; Kostenangaben der
beiden Fehlanfragen fehlen. Dafür Reserve 0,001256 USD, nicht als tatsächliche
Ausgabe behauptet. Gesamtbudget bleibt 1 USD.

## 653 Anfragen ab Sequenz 848 sind noch unversucht. Der konkrete Vorschlag zur

Fortsetzung liegt unter continuation-2-proposal/plan.json und PROTOKOLL.txt.
Er erweitert die dokumentierte Behandlung einzelner vorübergehender Server-,
Timeout- und Verbindungsfehler; ohne Zustimmung wird diese Regel nicht aktiviert.

Vorabplan, Rohantworten, Fehler, Planfassungen und Freigabe der ersten Fortsetzung
sind unverändert gespeichert. Zusätzliche Sicherung: separates Checkpoint847-ZIP.
Der vollständige Pilot und seine abschließende Auswertung sind nicht abgeschlossen.
Keine Ergebnisbehauptungen für nicht erhobene Anfragen. Kein Git-Push.

<!-- TXT-SHA256: 5456e2019aecaf254e50595f9595cb8e71caad24cba65240d17f97caa4939dff -->
