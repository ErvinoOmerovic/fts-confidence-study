# VORSCHLAG ZUR DOKUMENTIERTEN FORTSETZUNG

> Historischer Stand; ursprüngliche Fassung: [PROTOKOLL.txt](https://github.com/ErvinoOmerovic/fts-confidence-study/blob/ed76c4f9e7d97fcc847ec60f0e31f127b5e38312/docs/exploratory-pilot/2026-12-07/continuation-proposal/PROTOKOLL.txt). Spätere Entscheidungen ersetzen diesen historischen Stand nicht rückwirkend.

Die erste Ausführung hat bei Anfrage 249 wegen HTTP 502 von SiliconFlow angehalten.

## 248 Antworten und der Fehlerdatensatz sind unverändert erhalten. Eine normale

Modellantwort liegt für diese Originalkontrolle nicht vor. Kosten dieser fehl-
geschlagenen Anfrage sind nicht angegeben und werden nicht als null behauptet.

Vorgeschlagene Fortsetzung nur nach Zustimmung: Aufträge 250 bis 1500 in exakt
der zuvor festgelegten Reihenfolge. Keine Wiederholung von Anfrage 249 oder
bereits beantworteten Aufträgen. Modelle, Prompts, Schema und Einstellungen gleich.
Einzelne weitere HTTP-502-Fehler als fehlende Messungen speichern und jeweils nur
mit der nächsten unversuchten Anfrage fortfahren. Bei anderen Fehlern, drei
aufeinanderfolgenden oder zehn gesamten 502-Fehlern stoppen. Keine stillen Fallbacks.
Die Änderung gegenüber dem ursprünglichen Stopp-Protokoll wird vor der Fortsetzung
festgehalten. Der Gesamtumfang bleibt maximal 1500 Versuche, nicht 1500 garantierte
Antworten. Jede fehlende Antwort und ihre betroffene Zelle werden ausgewiesen.
Gesamtbudget bleibt 1 USD einschließlich bekannter Kosten und Reserven für nicht
bezifferte Fehlanfragen. Das ist keine kontoübergreifende Ausgabensperre.
Originale Laufdateien werden nicht umgeschrieben. Die getrennten Laufabschnitte
werden über globale Sequenznummern zusammengeführt und auf Lücken/Duplikate geprüft.

<!-- TXT-SHA256: 31ef388773902c446af7233529235e2810160e0b98035cce63ebc7d0f87f06b7 -->
